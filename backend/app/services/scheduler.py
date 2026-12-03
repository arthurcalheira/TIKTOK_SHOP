from __future__ import annotations

from datetime import datetime, timedelta, timezone
from typing import Any
from zoneinfo import ZoneInfo

from sqlalchemy.orm import Session

from app.config import get_settings, load_playbook_rules
from app.models import MetricRecord, ScheduleSlot, VideoVariation
from app.services.utils import get_runtime_setting


def _compute_hour_boost(db: Session) -> dict[int, float]:
    """Reads historical MetricRecords to boost hours with proven sales/views on Fran's account."""
    records = db.query(MetricRecord).filter(MetricRecord.posted_hour.isnot(None)).all()
    if not records:
        return {}
    buckets: dict[int, list[float]] = {}
    for rec in records:
        score = (rec.orders * 40.0) + (rec.gmv_brl * 0.5) + (rec.views * 0.002) + rec.retention_3s_pct
        buckets.setdefault(int(rec.posted_hour), []).append(score)
    return {h: sum(vals) / len(vals) for h, vals in buckets.items()}


def _select_day_slots(
    day_date: datetime,
    posts_per_day: int,
    rules: dict[str, Any],
    hour_boost: dict[int, float],
) -> list[dict[str, Any]]:
    sched = rules.get("scheduling") or {}
    is_weekend = day_date.weekday() >= 5
    raw_slots = list(sched.get("weekend_slots" if is_weekend else "weekday_slots") or [])

    # Sort by priority (lower number = better), boosted by analytics if available
    def sort_key(slot: dict[str, Any]) -> tuple[float, int]:
        hour = int(slot["time"].split(":")[0])
        boost = hour_boost.get(hour, 0.0)
        return (-boost, int(slot.get("priority", 5)))

    ranked = sorted(raw_slots, key=sort_key)[:posts_per_day]
    # Return chronologically sorted within the day
    return sorted(ranked, key=lambda s: s["time"])


def generate_smart_schedule(
    db: Session,
    posts_per_day: int | None = None,
    min_hours_between_same_piece: int | None = None,
    start_date_str: str | None = None,
    variation_ids: list[int] | None = None,
    reschedule_existing: bool = False,
) -> dict[str, Any]:
    """
    Distributes approved/ready variations across 4-6 daily Brazil peak slots while strictly enforcing:
    1. Anti-repetition: minimum hours between ANY two variations of the same clothing piece.
    2. Format alternation: avoids posting two identical formats back-to-back.
    3. Format-to-slot affinity: matches talking_head to lunch/prime-time & visual_tryon to fast-scroll hours.
    """
    settings = get_settings()
    rules = load_playbook_rules()
    tz = ZoneInfo(settings.timezone)

    ppd = posts_per_day or int(get_runtime_setting(db, "posts_per_day", str(settings.posts_per_day)))
    ppd = max(1, min(6, ppd))
    min_gap_h = (
        min_hours_between_same_piece
        if min_hours_between_same_piece is not None
        else int(
            get_runtime_setting(
                db,
                "min_hours_between_same_piece",
                str(settings.min_hours_between_same_piece),
            )
        )
    )
    avoid_same_fmt = bool((rules.get("scheduling") or {}).get("avoid_consecutive_same_format", True))

    if reschedule_existing:
        db.query(ScheduleSlot).filter(ScheduleSlot.status == "scheduled").delete()
        db.commit()

    # Load existing active slots to respect piece spacing and occupied timestamps
    existing_slots = (
        db.query(ScheduleSlot)
        .filter(ScheduleSlot.status.in_(["scheduled", "notified", "sent_draft", "exported", "posted"]))
        .order_by(ScheduleSlot.scheduled_at.asc())
        .all()
    )
    occupied_times: set[datetime] = set()
    piece_times: dict[int, list[datetime]] = {}
    already_scheduled_var_ids: set[int] = set()
    last_format_overall: str | None = None

    for sl in existing_slots:
        dt_utc = sl.scheduled_at
        if dt_utc.tzinfo is None:
            dt_utc = dt_utc.replace(tzinfo=timezone.utc)
        occupied_times.add(dt_utc.replace(second=0, microsecond=0))
        already_scheduled_var_ids.add(sl.variation_id)
        var_obj = db.get(VideoVariation, sl.variation_id)
        if var_obj:
            piece_times.setdefault(var_obj.piece_id, []).append(dt_utc)
            last_format_overall = var_obj.format_type

    # Candidate variations to schedule
    q = db.query(VideoVariation)
    if variation_ids:
        q = q.filter(VideoVariation.id.in_(variation_ids))
    else:
        q = q.filter(VideoVariation.status.in_(["approved", "ready"]))
    candidates = [v for v in q.order_by(VideoVariation.piece_id.asc(), VideoVariation.id.asc()).all() if v.id not in already_scheduled_var_ids]

    if not candidates:
        return {"scheduled_count": 0, "slots": [], "message": "Nenhuma variação pendente para agendar."}

    now_local = datetime.now(tz)
    if start_date_str:
        base_day = datetime.strptime(start_date_str, "%Y-%m-%d").replace(tzinfo=tz)
    else:
        base_day = now_local.replace(hour=0, minute=0, second=0, microsecond=0)

    hour_boost = _compute_hour_boost(db)
    pending = list(candidates)
    created_slots: list[ScheduleSlot] = []

    day_offset = 0
    max_days = 45
    while pending and day_offset < max_days:
        current_day = base_day + timedelta(days=day_offset)
        day_slots = _select_day_slots(current_day, ppd, rules, hour_boost)

        for slot_cfg in day_slots:
            if not pending:
                break
            hh, mm = map(int, slot_cfg["time"].split(":"))
            slot_local = current_day.replace(hour=hh, minute=mm, second=0, microsecond=0)
            if slot_local <= now_local + timedelta(minutes=5):
                continue

            slot_utc = slot_local.astimezone(timezone.utc)
            if slot_utc in occupied_times:
                continue

            preferred = set(slot_cfg.get("preferred_formats") or [])

            # Pick best eligible variation obeying anti-repetition spacing
            def candidate_score(v: VideoVariation) -> tuple[int, int, int]:
                # Check strict piece spacing
                times = piece_times.get(v.piece_id) or []
                violates_gap = any(abs((slot_utc - t).total_seconds()) < min_gap_h * 3600 for t in times)
                if violates_gap:
                    return (99, 99, v.id)
                fmt_match = 0 if v.format_type in preferred else 1
                consec_penalty = 1 if (avoid_same_fmt and last_format_overall == v.format_type) else 0
                return (consec_penalty, fmt_match, len(times))

            eligible = [v for v in pending if candidate_score(v)[0] < 99]
            if not eligible:
                continue

            eligible.sort(key=candidate_score)
            chosen = eligible[0]
            pending.remove(chosen)

            slot_row = ScheduleSlot(
                variation_id=chosen.id,
                scheduled_at=slot_utc,
                slot_label=slot_cfg.get("label", slot_cfg["time"]),
                status="scheduled",
            )
            db.add(slot_row)
            chosen.status = "scheduled"
            occupied_times.add(slot_utc)
            piece_times.setdefault(chosen.piece_id, []).append(slot_utc)
            last_format_overall = chosen.format_type
            created_slots.append(slot_row)

        day_offset += 1

    db.commit()
    return {
        "scheduled_count": len(created_slots),
        "unscheduled_count": len(pending),
        "posts_per_day": ppd,
        "min_hours_between_same_piece": min_gap_h,
        "slot_ids": [s.id for s in created_slots],
    }
