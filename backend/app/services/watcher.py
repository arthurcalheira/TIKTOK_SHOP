from __future__ import annotations

import logging
from typing import Any

from sqlalchemy.orm import Session

from app.models import Piece, RawAsset
from app.services.delivery.telegram_bot import send_telegram_text, telegram_is_configured
from app.services.drive_sync import sync_drive_root
from app.services.preparer import prepare_pieces
from app.services.utils import write_manifest

logger = logging.getLogger(__name__)


def get_unplanned_pieces(db: Session) -> list[dict[str, Any]]:
    """Returns all pieces that have raw video assets but no VideoVariations created yet."""
    pieces = db.query(Piece).order_by(Piece.created_at.asc()).all()
    pending: list[dict[str, Any]] = []
    for p in pieces:
        video_assets = [a for a in p.assets if a.media_type == "video"]
        if not video_assets:
            continue
        if len(p.variations) == 0:
            pending.append(
                {
                    "piece_id": p.id,
                    "piece_name": p.name,
                    "slug": p.slug,
                    "video_count": len(video_assets),
                    "prepared_count": sum(1 for a in video_assets if a.status == "prepared"),
                    "storyboards": [a.storyboard_path for a in video_assets if a.storyboard_path],
                }
            )
    return pending


def poll_drive_and_notify(db: Session, auto_prepare_new: bool = True) -> dict[str, Any]:
    """
    Runs periodically on the VPS:
      1) Checks Fran's Google Drive root folder for new subfolders / .MOV files.
      2) If nothing new arrived, exits quietly (zero spam).
      3) If new assets arrived, downloads & pre-prepares them (ffprobe + faster-whisper + storyboards)
         and sends ONE clean Telegram alert ready for your weekly 1-line Gemini Neon batch!
    """
    existing_asset_ids = {
        row[0] for row in db.query(RawAsset.id).all()
    }
    sync_res = sync_drive_root(db, download_files=auto_prepare_new)

    new_assets = (
        db.query(RawAsset)
        .filter(~RawAsset.id.in_(existing_asset_ids))
        .all()
        if existing_asset_ids
        else db.query(RawAsset).all()
    )

    if sync_res["pieces_added"] == 0 and sync_res["assets_added"] == 0:
        return {"changed": False, "notified": False, "sync": sync_res}

    new_piece_ids = sorted({a.piece_id for a in new_assets})
    prep_res = None
    if auto_prepare_new and new_piece_ids:
        prep_res = prepare_pieces(db, piece_ids=new_piece_ids)
    else:
        write_manifest(db)

    piece_names = [
        p.name
        for p in db.query(Piece).filter(Piece.id.in_(new_piece_ids)).order_by(Piece.name.asc()).all()
    ]
    unplanned = get_unplanned_pieces(db)

    notified = False
    if telegram_is_configured(db):
        lines = [
            "👗 *Novos arquivos detectados no Drive da Fran!*",
            "",
            f"• *Novas peças:* {sync_res['pieces_added']} | *Novos arquivos:* {sync_res['assets_added']}",
        ]
        if piece_names:
            lines.append("• *Pastas atualizadas:* " + ", ".join(piece_names[:10]))
        if prep_res:
            lines.append(
                f"• *Pré-preparo pronto:* {prep_res['prepared_count']} vídeo(s) transcritos e com storyboard 4×3."
            )
        lines += [
            f"• *Total aguardando direção do Neon:* {len(unplanned)} peça(s)",
            "",
            "💡 Quando quiser gerar os vídeos da semana de uma vez, abra o Antigravity na VPS e mande apenas:",
            "`processa tudo de novo`",
        ]
        try:
            notified = send_telegram_text(db, "\n".join(lines))
        except Exception as exc:  # noqa: BLE001
            logger.warning("Falha ao enviar alerta de novas peças no Telegram: %s", exc)

    return {
        "changed": True,
        "notified": notified,
        "sync": sync_res,
        "prepare": prep_res,
        "new_pieces": piece_names,
        "unplanned_count": len(unplanned),
    }
