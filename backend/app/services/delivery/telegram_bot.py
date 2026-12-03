from __future__ import annotations

import json
import logging
from datetime import datetime, timedelta, timezone
from pathlib import Path
from typing import Any
from zoneinfo import ZoneInfo

import httpx
from sqlalchemy.orm import Session

from app.config import get_settings
from app.models import Piece, ScheduleSlot, VideoVariation
from app.services.utils import get_runtime_setting

logger = logging.getLogger(__name__)


def telegram_is_configured(db: Session) -> bool:
    settings = get_settings()
    token = get_runtime_setting(db, "telegram_bot_token", settings.telegram_bot_token).strip()
    chat_id = get_runtime_setting(db, "telegram_chat_id", settings.telegram_chat_id).strip()
    return bool(token and chat_id)


def send_telegram_text(db: Session, text: str, parse_mode: str = "Markdown") -> bool:
    """Sends a lightweight notification message to the configured Telegram chat."""
    settings = get_settings()
    token = get_runtime_setting(db, "telegram_bot_token", settings.telegram_bot_token).strip()
    chat_id = get_runtime_setting(db, "telegram_chat_id", settings.telegram_chat_id).strip()
    if not token or not chat_id:
        return False

    base_url = f"https://api.telegram.org/bot{token}"
    with httpx.Client(timeout=20.0) as client:
        resp = client.post(
            f"{base_url}/sendMessage",
            json={
                "chat_id": chat_id,
                "text": text[:4000],
                "parse_mode": parse_mode,
            },
        )
    resp.raise_for_status()
    return True


def send_variation_to_telegram(
    db: Session,
    variation: VideoVariation,
    slot: ScheduleSlot | None = None,
) -> dict[str, Any]:
    """
    Sends 2 messages to the user's Telegram:
      1) The rendered MP4 video with piece info, cart product hint, and trending sound tips.
      2) A clean standalone message containing ONLY the caption + hashtags for 1-tap copy on mobile.
    """
    settings = get_settings()
    token = get_runtime_setting(db, "telegram_bot_token", settings.telegram_bot_token).strip()
    chat_id = get_runtime_setting(db, "telegram_chat_id", settings.telegram_chat_id).strip()
    if not token or not chat_id:
        raise RuntimeError(
            "Telegram não configurado. Informe TELEGRAM_BOT_TOKEN e TELEGRAM_CHAT_ID nas Configurações ou .env."
        )

    if not variation.render_path or not Path(variation.render_path).exists():
        raise FileNotFoundError(f"MP4 renderizado não encontrado para variação #{variation.id}.")

    piece = db.get(Piece, variation.piece_id)
    piece_name = piece.name if piece else f"Peça #{variation.piece_id}"
    tz = ZoneInfo(settings.timezone)

    sched_text = "Postar agora"
    if slot and slot.scheduled_at:
        dt = slot.scheduled_at
        if dt.tzinfo is None:
            dt = dt.replace(tzinfo=timezone.utc)
        sched_text = f"{dt.astimezone(tz).strftime('%d/%m às %H:%M')} ({slot.slot_label})"

    sounds = json.loads(variation.suggested_sounds_json or "[]")
    sounds_line = " | ".join(sounds[:2]) if sounds else "Escolher áudio em alta no TikTok Brasil"
    audio_badge = "Voz limpa (som em alta 2–4%)" if variation.audio_mode == "clean_voice" else "Mudo (pôr som viral 100%)"

    video_caption = (
        f"👗 *{piece_name}* ({variation.variation_code})\n"
        f"⏰ *Horário:* {sched_text}\n"
        f"🎬 *Formato:* {variation.format_type} ({variation.rendered_duration_sec or 0:.1f}s)\n"
        f"🛒 *Carrinho:* {variation.product_search_hint or piece_name}\n"
        f"🎵 *Áudio:* {audio_badge}\n"
        f"🔥 *Sugestão de som:* {sounds_line}"
    )

    hashtags = json.loads(variation.hashtags_json or "[]")
    copy_text = variation.caption.strip()
    if hashtags:
        copy_text = f"{copy_text}\n\n{' '.join(hashtags)}".strip()

    base_url = f"https://api.telegram.org/bot{token}"
    mp4_path = Path(variation.render_path)

    with httpx.Client(timeout=120.0) as client:
        with open(mp4_path, "rb") as fh:
            resp_vid = client.post(
                f"{base_url}/sendVideo",
                data={
                    "chat_id": chat_id,
                    "caption": video_caption[:1024],
                    "parse_mode": "Markdown",
                    "supports_streaming": "true",
                },
                files={"video": (mp4_path.name, fh, "video/mp4")},
            )
        resp_vid.raise_for_status()
        vid_json = resp_vid.json()

        resp_copy = client.post(
            f"{base_url}/sendMessage",
            json={
                "chat_id": chat_id,
                "text": copy_text or piece_name,
            },
        )
        resp_copy.raise_for_status()

    if slot:
        slot.telegram_notified_at = datetime.now(timezone.utc)
        if slot.status == "scheduled":
            slot.status = "notified"
    if variation.status in ("ready", "approved", "scheduled"):
        variation.status = "delivered"
    db.commit()

    return {
        "variation_id": variation.id,
        "telegram_message_id": (vid_json.get("result") or {}).get("message_id"),
        "chat_id": chat_id,
    }


def check_due_telegram_alerts(db: Session) -> int:
    """Called periodically by APScheduler to alert the user right before each scheduled post."""
    if not telegram_is_configured(db):
        return 0

    settings = get_settings()
    lead_mins = int(
        get_runtime_setting(
            db, "telegram_notify_minutes_before", str(settings.telegram_notify_minutes_before)
        )
    )
    now_utc = datetime.now(timezone.utc)
    window_end = now_utc + timedelta(minutes=lead_mins)

    due_slots = (
        db.query(ScheduleSlot)
        .filter(
            ScheduleSlot.status == "scheduled",
            ScheduleSlot.telegram_notified_at.is_(None),
            ScheduleSlot.scheduled_at <= window_end,
            ScheduleSlot.scheduled_at >= now_utc - timedelta(hours=2),
        )
        .all()
    )

    sent = 0
    for slot in due_slots:
        var = db.get(VideoVariation, slot.variation_id)
        if not var or not var.render_path or not Path(var.render_path).exists():
            continue
        try:
            send_variation_to_telegram(db, var, slot=slot)
            sent += 1
        except Exception as exc:  # noqa: BLE001
            logger.warning("Falha ao enviar alerta Telegram do slot #%s: %s", slot.id, exc)
    return sent
