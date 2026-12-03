from __future__ import annotations

import json
import secrets
import time
from pathlib import Path
from typing import Any
from urllib.parse import urlencode

import httpx
from sqlalchemy.orm import Session

from app.config import get_settings
from app.models import ScheduleSlot, VideoVariation
from app.services.utils import get_runtime_setting

TIKTOK_AUTH_URL = "https://www.tiktok.com/v2/auth/authorize/"
TIKTOK_TOKEN_URL = "https://open.tiktokapis.com/v2/oauth/token/"
TIKTOK_INBOX_INIT_URL = "https://open.tiktokapis.com/v2/post/publish/inbox/video/init/"


def _tokens_path() -> Path:
    settings = get_settings()
    return settings.resolve_path(settings.tiktok_tokens_file)


def load_tiktok_tokens() -> dict[str, Any] | None:
    p = _tokens_path()
    if not p.exists():
        return None
    try:
        return json.loads(p.read_text(encoding="utf-8"))
    except Exception:  # noqa: BLE001
        return None


def save_tiktok_tokens(data: dict[str, Any]) -> None:
    p = _tokens_path()
    p.parent.mkdir(parents=True, exist_ok=True)
    data["saved_at"] = int(time.time())
    p.write_text(json.dumps(data, ensure_ascii=False, indent=2), encoding="utf-8")


def tiktok_status(db: Session) -> dict[str, Any]:
    settings = get_settings()
    client_key = get_runtime_setting(db, "tiktok_client_key", settings.tiktok_client_key).strip()
    client_secret = get_runtime_setting(db, "tiktok_client_secret", settings.tiktok_client_secret).strip()
    tokens = load_tiktok_tokens()
    connected = bool(tokens and tokens.get("access_token"))
    return {
        "configured": bool(client_key and client_secret),
        "connected": connected,
        "open_id": (tokens or {}).get("open_id"),
        "scope": (tokens or {}).get("scope"),
    }


def build_oauth_authorize_url(db: Session) -> dict[str, str]:
    settings = get_settings()
    client_key = get_runtime_setting(db, "tiktok_client_key", settings.tiktok_client_key).strip()
    redirect_uri = get_runtime_setting(db, "tiktok_redirect_uri", settings.tiktok_redirect_uri).strip()
    if not client_key:
        raise RuntimeError(
            "Informe TIKTOK_CLIENT_KEY e TIKTOK_CLIENT_SECRET (do TikTok Developers) antes de conectar."
        )
    state = secrets.token_urlsafe(16)
    params = {
        "client_key": client_key,
        "scope": "video.upload",
        "response_type": "code",
        "redirect_uri": redirect_uri,
        "state": state,
    }
    return {"authorize_url": f"{TIKTOK_AUTH_URL}?{urlencode(params)}", "state": state}


def exchange_code_for_token(db: Session, code: str) -> dict[str, Any]:
    settings = get_settings()
    client_key = get_runtime_setting(db, "tiktok_client_key", settings.tiktok_client_key).strip()
    client_secret = get_runtime_setting(db, "tiktok_client_secret", settings.tiktok_client_secret).strip()
    redirect_uri = get_runtime_setting(db, "tiktok_redirect_uri", settings.tiktok_redirect_uri).strip()

    with httpx.Client(timeout=30.0) as client:
        resp = client.post(
            TIKTOK_TOKEN_URL,
            headers={"Content-Type": "application/x-www-form-urlencoded"},
            data={
                "client_key": client_key,
                "client_secret": client_secret,
                "code": code,
                "grant_type": "authorization_code",
                "redirect_uri": redirect_uri,
            },
        )
    resp.raise_for_status()
    payload = resp.json()
    if "access_token" not in payload:
        raise RuntimeError(f"TikTok OAuth falhou: {payload}")
    save_tiktok_tokens(payload)
    return payload


def refresh_access_token(db: Session) -> str:
    tokens = load_tiktok_tokens()
    if not tokens or not tokens.get("refresh_token"):
        raise RuntimeError("Conta do TikTok não conectada via OAuth.")

    saved_at = int(tokens.get("saved_at", 0))
    expires_in = int(tokens.get("expires_in", 86400))
    if time.time() < saved_at + expires_in - 300:
        return str(tokens["access_token"])

    settings = get_settings()
    client_key = get_runtime_setting(db, "tiktok_client_key", settings.tiktok_client_key).strip()
    client_secret = get_runtime_setting(db, "tiktok_client_secret", settings.tiktok_client_secret).strip()

    with httpx.Client(timeout=30.0) as client:
        resp = client.post(
            TIKTOK_TOKEN_URL,
            headers={"Content-Type": "application/x-www-form-urlencoded"},
            data={
                "client_key": client_key,
                "client_secret": client_secret,
                "grant_type": "refresh_token",
                "refresh_token": tokens["refresh_token"],
            },
        )
    resp.raise_for_status()
    new_payload = resp.json()
    if "access_token" not in new_payload:
        raise RuntimeError(f"Falha ao renovar token do TikTok: {new_payload}")
    save_tiktok_tokens(new_payload)
    return str(new_payload["access_token"])


def upload_variation_to_tiktok_drafts(
    db: Session,
    variation: VideoVariation,
    slot: ScheduleSlot | None = None,
) -> dict[str, Any]:
    """
    Uploads the rendered MP4 straight to the creator's TikTok Inbox / Drafts via official
    Content Posting API v2 (video.upload). 100% compliant — zero ban risk.
    """
    if not variation.render_path or not Path(variation.render_path).exists():
        raise FileNotFoundError(f"MP4 renderizado não encontrado para variação #{variation.id}.")

    access_token = refresh_access_token(db)
    mp4_path = Path(variation.render_path)
    file_size = mp4_path.stat().st_size

    # TikTok FILE_UPLOAD chunk sizing (10MB chunks for files > 10MB, else single chunk)
    chunk_size = file_size if file_size <= 10 * 1024 * 1024 else 10 * 1024 * 1024
    total_chunks = max(1, (file_size + chunk_size - 1) // chunk_size)

    init_body = {
        "source_info": {
            "source": "FILE_UPLOAD",
            "video_size": file_size,
            "chunk_size": chunk_size,
            "total_chunk_count": total_chunks,
        }
    }

    with httpx.Client(timeout=180.0) as client:
        init_resp = client.post(
            TIKTOK_INBOX_INIT_URL,
            headers={
                "Authorization": f"Bearer {access_token}",
                "Content-Type": "application/json; charset=UTF-8",
            },
            json=init_body,
        )
        init_resp.raise_for_status()
        init_data = init_resp.json()
        err = init_data.get("error") or {}
        if err.get("code") not in (None, "ok"):
            raise RuntimeError(f"TikTok Draft Init falhou: {init_data}")

        data_obj = init_data.get("data") or {}
        upload_url = data_obj.get("upload_url")
        publish_id = data_obj.get("publish_id")
        if not upload_url or not publish_id:
            raise RuntimeError(f"Resposta inesperada do TikTok Inbox API: {init_data}")

        with open(mp4_path, "rb") as fh:
            offset = 0
            while offset < file_size:
                chunk = fh.read(chunk_size)
                end_byte = offset + len(chunk) - 1
                put_resp = client.put(
                    upload_url,
                    headers={
                        "Content-Type": "video/mp4",
                        "Content-Length": str(len(chunk)),
                        "Content-Range": f"bytes {offset}-{end_byte}/{file_size}",
                    },
                    content=chunk,
                )
                put_resp.raise_for_status()
                offset += len(chunk)

    if slot:
        slot.tiktok_publish_id = str(publish_id)
        slot.status = "sent_draft"
    if variation.status in ("ready", "approved", "scheduled"):
        variation.status = "delivered"
    db.commit()

    return {
        "variation_id": variation.id,
        "publish_id": publish_id,
        "file_size_bytes": file_size,
    }
