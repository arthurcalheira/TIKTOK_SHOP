from __future__ import annotations

import json
import re
import unicodedata
from pathlib import Path
from typing import Any

from sqlalchemy.orm import Session

from app.config import get_settings
from app.models import AppSetting, Piece


def slugify(text: str) -> str:
    normalized = unicodedata.normalize("NFKD", text).encode("ascii", "ignore").decode("ascii")
    slug = re.sub(r"[^a-zA-Z0-9]+", "-", normalized.lower()).strip("-")
    return slug or "peca"


def safe_filename(name: str) -> str:
    cleaned = re.sub(r"[^\w.\-]+", "_", name, flags=re.UNICODE).strip("._")
    return cleaned or "media"


def get_runtime_setting(db: Session, key: str, default: str = "") -> str:
    row = db.get(AppSetting, key)
    if row is not None and row.value is not None and row.value != "":
        return row.value
    settings = get_settings()
    if hasattr(settings, key):
        val = getattr(settings, key)
        return "" if val is None else str(val)
    return default


def set_runtime_settings(db: Session, values: dict[str, str]) -> dict[str, str]:
    for key, value in values.items():
        row = db.get(AppSetting, key)
        if row is None:
            db.add(AppSetting(key=key, value=str(value)))
        else:
            row.value = str(value)
    db.commit()
    return get_all_runtime_settings(db)


def get_all_runtime_settings(db: Session) -> dict[str, str]:
    settings = get_settings()
    keys = [
        "default_drive_folder_url",
        "google_drive_output_folder_id",
        "drive_poll_interval_minutes",
        "whisper_enabled",
        "whisper_model",
        "posts_per_day",
        "min_hours_between_same_piece",
        "telegram_bot_token",
        "telegram_chat_id",
        "telegram_notify_minutes_before",
        "tiktok_client_key",
        "tiktok_client_secret",
        "tiktok_redirect_uri",
        "creatok_connection_uid",
        "creatok_auto_music_visuals",
    ]
    result: dict[str, str] = {}
    for k in keys:
        result[k] = get_runtime_setting(db, k, str(getattr(settings, k, "")))
    return result


def write_manifest(db: Session, output_path: Path | None = None) -> Path:
    """Exports a clean JSON manifest of all pieces, assets, transcripts, and storyboards for Gemini Neon."""
    settings = get_settings()
    target = output_path or (settings.work_dir / "manifest.json")
    target.parent.mkdir(parents=True, exist_ok=True)

    all_pieces = db.query(Piece).order_by(Piece.name.asc()).all()
    pieces = [
        p
        for p in all_pieces
        if not (p.status == "split" and not any(a.media_type in ("video", "image") for a in p.assets))
    ]
    payload: dict[str, Any] = {
        "creator": "Fran Calheira",
        "market": "TikTok Shop Brasil (Afiliada)",
        "total_pieces": len(pieces),
        "pieces": [],
    }
    for piece in pieces:
        active_assets = [a for a in piece.assets if a.media_type in ("video", "image")]
        piece_entry: dict[str, Any] = {
            "piece_id": piece.id,
            "piece_name": piece.name,
            "slug": piece.slug,
            "drive_folder_id": piece.drive_folder_id,
            "product_url": piece.product_url,
            "product_hint": piece.product_hint or piece.name,
            "creatok_product_id": piece.creatok_product_id,
            "creatok_product_title": piece.creatok_product_title,
            "notes": piece.notes,
            "asset_count": len(active_assets),
            "assets": [],
        }
        for asset in sorted(active_assets, key=lambda a: (a.filename, a.id)):
            silences = json.loads(asset.silences_json) if asset.silences_json else []
            piece_entry["assets"].append(
                {
                    "asset_id": asset.id,
                    "drive_file_id": asset.drive_file_id,
                    "filename": asset.filename,
                    "media_type": asset.media_type,
                    "local_path": asset.local_path,
                    "storyboard_path": asset.storyboard_path,
                    "duration_sec": asset.duration_sec,
                    "width": asset.width,
                    "height": asset.height,
                    "fps": asset.fps,
                    "is_hdr": asset.is_hdr,
                    "has_audio": asset.has_audio,
                    "has_speech": asset.has_speech,
                    "speech_ratio": asset.speech_ratio,
                    "transcript_text": asset.transcript_text,
                    "silences": silences,
                    "scene_group": asset.scene_group,
                    "status": asset.status,
                }
            )
        payload["pieces"].append(piece_entry)

    target.write_text(json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8")
    return target
