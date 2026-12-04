from __future__ import annotations

import json
from datetime import timezone
from zoneinfo import ZoneInfo

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from app.config import get_settings
from app.database import get_db
from app.models import Piece, ScheduleSlot, VideoVariation
from app.schemas import ScheduleGenerateRequest, SlotRescheduleRequest
from app.services.scheduler import generate_smart_schedule

router = APIRouter(prefix="/api/schedule", tags=["schedule"])


def _serialize_slot(slot: ScheduleSlot, db: Session) -> dict:
    settings = get_settings()
    tz = ZoneInfo(settings.timezone)
    var = db.get(VideoVariation, slot.variation_id)
    piece = db.get(Piece, var.piece_id) if var else None

    dt = slot.scheduled_at
    if dt.tzinfo is None:
        dt = dt.replace(tzinfo=timezone.utc)
    local_dt = dt.astimezone(tz)

    hashtags = json.loads(var.hashtags_json or "[]") if var else []
    sounds = json.loads(var.suggested_sounds_json or "[]") if var else []
    full_caption = (var.caption or "").strip() if var else ""
    if hashtags:
        full_caption = f"{full_caption}\n\n{' '.join(hashtags)}".strip()

    chosen_music_title = slot.creatok_music_title
    if not chosen_music_title and var and var.creatok_music_json:
        try:
            m_obj = json.loads(var.creatok_music_json)
            if isinstance(m_obj, dict):
                chosen_music_title = m_obj.get("title") or m_obj.get("name") or m_obj.get("music_name")
        except Exception:  # noqa: BLE001
            pass

    return {
        "id": slot.id,
        "variation_id": slot.variation_id,
        "piece_id": piece.id if piece else None,
        "piece_name": piece.name if piece else "Peça",
        "variation_code": var.variation_code if var else "",
        "title": var.title if var else "",
        "format_type": var.format_type if var else "visual_tryon",
        "audio_mode": var.audio_mode if var else "mute_for_trending",
        "duration_sec": var.rendered_duration_sec if var else None,
        "hook_text": var.hook_text if var else None,
        "full_caption": full_caption,
        "product_search_hint": (var.product_search_hint if var else None) or (piece.name if piece else ""),
        "suggested_sounds": sounds,
        "video_url": f"/api/media/render/{var.id}" if var and var.render_path else None,
        "thumb_url": f"/api/media/thumb/{var.id}" if var and var.thumb_path else None,
        "scheduled_at": dt.isoformat(),
        "local_date": local_dt.strftime("%Y-%m-%d"),
        "local_time": local_dt.strftime("%H:%M"),
        "local_weekday": local_dt.strftime("%a"),
        "slot_label": slot.slot_label,
        "status": slot.status,
        "telegram_notified_at": slot.telegram_notified_at.isoformat() if slot.telegram_notified_at else None,
        "tiktok_publish_id": slot.tiktok_publish_id,
        "creatok_job_id": slot.creatok_job_id,
        "creatok_music_title": chosen_music_title,
        "creatok_product_id": piece.creatok_product_id if piece else None,
        "creatok_product_title": piece.creatok_product_title if piece else None,
        "exported_path": slot.exported_path,
    }


@router.get("")
def list_schedule(db: Session = Depends(get_db)):
    slots = db.query(ScheduleSlot).order_by(ScheduleSlot.scheduled_at.asc()).all()
    serialized = [_serialize_slot(s, db) for s in slots]

    # Group by local_date for clean calendar display
    days: dict[str, list[dict]] = {}
    for item in serialized:
        days.setdefault(item["local_date"], []).append(item)

    return {
        "total_slots": len(serialized),
        "slots": serialized,
        "days": [{"date": d, "slots": items} for d, items in sorted(days.items())],
    }


@router.post("/generate")
def generate_schedule(body: ScheduleGenerateRequest, db: Session = Depends(get_db)):
    return generate_smart_schedule(
        db,
        posts_per_day=body.posts_per_day,
        min_hours_between_same_piece=body.min_hours_between_same_piece,
        start_date_str=body.start_date,
        variation_ids=body.variation_ids,
        reschedule_existing=body.reschedule_existing,
    )


@router.patch("/{slot_id}")
def reschedule_slot(slot_id: int, body: SlotRescheduleRequest, db: Session = Depends(get_db)):
    slot = db.get(ScheduleSlot, slot_id)
    if slot is None:
        raise HTTPException(status_code=404, detail="Slot de agendamento não encontrado.")
    dt = body.scheduled_at
    if dt.tzinfo is None:
        tz = ZoneInfo(get_settings().timezone)
        dt = dt.replace(tzinfo=tz)
    slot.scheduled_at = dt.astimezone(timezone.utc)
    if body.slot_label is not None:
        slot.slot_label = body.slot_label
    if body.status is not None:
        slot.status = body.status
        if body.status == "posted":
            var = db.get(VideoVariation, slot.variation_id)
            if var:
                var.status = "posted"
    db.commit()
    db.refresh(slot)
    return _serialize_slot(slot, db)


@router.delete("")
def clear_schedule(include_posted: bool = True, db: Session = Depends(get_db)):
    """Unschedules all slots in the calendar without deleting any rendered videos or variations."""
    q = db.query(ScheduleSlot)
    if not include_posted:
        q = q.filter(ScheduleSlot.status != "posted")
    slots = q.all()

    removed = 0
    creatok_jobs = 0
    for slot in slots:
        if slot.creatok_job_id:
            creatok_jobs += 1
        var = db.get(VideoVariation, slot.variation_id)
        if var and var.status in ("scheduled", "delivered", "approved", "posted"):
            var.status = "ready" if var.render_path else "planned"
        db.delete(slot)
        removed += 1

    db.commit()
    return {"cleared_count": removed, "creatok_jobs_present": creatok_jobs}


@router.delete("/{slot_id}")
def delete_slot(slot_id: int, db: Session = Depends(get_db)):
    slot = db.get(ScheduleSlot, slot_id)
    if slot is None:
        raise HTTPException(status_code=404, detail="Slot não encontrado.")
    var = db.get(VideoVariation, slot.variation_id)
    if var and var.status in ("scheduled", "delivered"):
        var.status = "ready" if var.render_path else "planned"
    db.delete(slot)
    db.commit()
    return {"deleted": slot_id}
