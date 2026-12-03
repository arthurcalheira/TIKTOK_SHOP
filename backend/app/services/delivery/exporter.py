from __future__ import annotations

import json
import shutil
from datetime import datetime
from pathlib import Path
from typing import Any
from zoneinfo import ZoneInfo

from sqlalchemy.orm import Session

from app.config import get_settings
from app.models import Piece, ScheduleSlot, VideoVariation
from app.services.drive_sync import upload_file_to_drive
from app.services.utils import get_runtime_setting, slugify


def build_posting_sheet(
    piece: Piece,
    variation: VideoVariation,
    slot: ScheduleSlot | None = None,
) -> str:
    """Formats a crisp posting checklist & 1-tap caption copy sheet for the phone."""
    settings = get_settings()
    tz = ZoneInfo(settings.timezone)
    hashtags = json.loads(variation.hashtags_json or "[]")
    sounds = json.loads(variation.suggested_sounds_json or "[]")

    full_caption = variation.caption.strip()
    if hashtags:
        full_caption = f"{full_caption}\n\n{' '.join(hashtags)}".strip()

    sched_str = "Sem horário definido (pronto para postar)"
    if slot and slot.scheduled_at:
        dt = slot.scheduled_at
        if dt.tzinfo is None:
            dt = dt.replace(tzinfo=ZoneInfo("UTC"))
        local_dt = dt.astimezone(tz)
        sched_str = f"{local_dt.strftime('%d/%m/%Y às %H:%M')} ({slot.slot_label})"

    audio_tip = (
        "Áudio da voz já limpo e normalizado. No app do TikTok, adicione um som em alta em 2%–4% de volume (opcional)."
        if variation.audio_mode == "clean_voice"
        else "Vídeo renderizado SEM SOM ambiente — selecione a música em alta direto no app do TikTok (100% de volume)."
    )

    lines = [
        "==============================================================",
        f"PEÇA: {piece.name}",
        f"VARIAÇÃO: {variation.variation_code} — {variation.title}",
        f"FORMATO: {variation.format_type} | DURAÇÃO: {variation.rendered_duration_sec or 0:.1f}s",
        f"HORÁRIO PROGRAMADO (BR): {sched_str}",
        "==============================================================",
        "",
        "1) CARRINHO DO TIKTOK SHOP (ANEXAR PRODUTO):",
        f"   Buscar na vitrine: {variation.product_search_hint or piece.product_hint or piece.name}",
    ]
    if piece.product_url:
        lines.append(f"   Link referência: {piece.product_url}")

    lines += [
        "",
        "2) ÁUDIO / MÚSICA EM ALTA NO APP:",
        f"   {audio_tip}",
    ]
    for s in sounds:
        lines.append(f"   • {s}")

    lines += [
        "",
        "3) LEGENDA + HASHTAGS (COPIAR E COLAR NO TIKTOK):",
        "--------------------------------------------------------------",
        full_caption,
        "--------------------------------------------------------------",
        "",
        "4) CHECKLIST 20 SEGUNDOS NO CELULAR:",
        "   [ ] Abrir vídeo nos Rascunhos / Galeria",
        "   [ ] Selecionar música em alta no TikTok",
        "   [ ] Tocar em '+ Adicionar link' -> Produto TikTok Shop certo",
        "   [ ] Colar legenda acima e publicar/agendar!",
    ]
    return "\n".join(lines) + "\n"


def export_variation_package(
    db: Session,
    variation: VideoVariation,
    slot: ScheduleSlot | None = None,
    upload_to_drive: bool = False,
) -> dict[str, Any]:
    """Exports rendered MP4 + FICHA_POSTAGEM.txt into EDITADOS/YYYY-MM-DD/HHhMM_piece_var/."""
    settings = get_settings()
    tz = ZoneInfo(settings.timezone)

    if not variation.render_path or not Path(variation.render_path).exists():
        raise FileNotFoundError(
            f"Variação #{variation.id} ainda não foi renderizada ({variation.render_path})."
        )

    piece = db.get(Piece, variation.piece_id)
    if piece is None:
        raise ValueError(f"Peça #{variation.piece_id} não encontrada.")

    if slot and slot.scheduled_at:
        dt = slot.scheduled_at
        if dt.tzinfo is None:
            dt = dt.replace(tzinfo=ZoneInfo("UTC"))
        local_dt = dt.astimezone(tz)
        date_folder = local_dt.strftime("%Y-%m-%d")
        time_prefix = local_dt.strftime("%Hh%M")
    else:
        now_local = datetime.now(tz)
        date_folder = now_local.strftime("%Y-%m-%d")
        time_prefix = "SEM_HORARIO"

    folder_name = f"{time_prefix}_{piece.slug}_{slugify(variation.variation_code)}"
    target_dir = settings.exports_dir / date_folder / folder_name
    target_dir.mkdir(parents=True, exist_ok=True)

    mp4_dest = target_dir / f"{folder_name}.mp4"
    shutil.copy2(variation.render_path, mp4_dest)

    sheet_text = build_posting_sheet(piece, variation, slot)
    sheet_dest = target_dir / "FICHA_POSTAGEM.txt"
    sheet_dest.write_text(sheet_text, encoding="utf-8")

    drive_file_id: str | None = None
    if upload_to_drive:
        out_folder_id = get_runtime_setting(
            db, "google_drive_output_folder_id", settings.google_drive_output_folder_id
        ).strip()
        if out_folder_id:
            drive_file_id = upload_file_to_drive(mp4_dest, out_folder_id, mp4_dest.name)
            upload_file_to_drive(sheet_dest, out_folder_id, f"{folder_name}_FICHA.txt")

    if slot:
        slot.exported_path = str(target_dir)
        if slot.status == "scheduled":
            slot.status = "exported"
    if variation.status in ("ready", "approved", "scheduled"):
        variation.status = "delivered"
    db.commit()

    return {
        "variation_id": variation.id,
        "export_dir": str(target_dir),
        "mp4_path": str(mp4_dest),
        "sheet_path": str(sheet_dest),
        "drive_file_id": drive_file_id,
    }
