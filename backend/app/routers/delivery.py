from __future__ import annotations

from fastapi import APIRouter, Depends, HTTPException
from fastapi.responses import PlainTextResponse, RedirectResponse
from sqlalchemy.orm import Session

from app.config import get_settings
from app.database import get_db
from app.models import Piece, ScheduleSlot, VideoVariation
from app.schemas import DeliverRequest
from app.services.delivery.creatok_publisher import (
    auto_match_piece_product,
    creatok_status,
    get_trending_and_searchable_music,
    list_creatok_connections,
    publish_variation_via_creatok,
    sync_and_list_products,
)
from app.services.delivery.exporter import build_posting_sheet, export_variation_package
from app.services.delivery.telegram_bot import send_variation_to_telegram, telegram_is_configured
from app.services.delivery.tiktok_drafts import (
    build_oauth_authorize_url,
    exchange_code_for_token,
    tiktok_status,
    upload_variation_to_tiktok_drafts,
)
from app.services.drive_sync import _build_drive_api_service

router = APIRouter(prefix="/api/delivery", tags=["delivery"])


@router.get("/status")
def delivery_status(db: Session = Depends(get_db)):
    settings = get_settings()
    return {
        "export_dir": str(settings.exports_dir),
        "telegram_configured": telegram_is_configured(db),
        "tiktok": tiktok_status(db),
        "creatok": creatok_status(db),
        "drive_upload_configured": _build_drive_api_service() is not None,
    }


@router.get("/creatok/status")
def get_creatok_status(db: Session = Depends(get_db)):
    return creatok_status(db)


@router.get("/creatok/connections")
def get_creatok_connections():
    try:
        return {"connections": list_creatok_connections()}
    except Exception as exc:  # noqa: BLE001
        raise HTTPException(status_code=400, detail=str(exc)) from exc


@router.get("/creatok/products")
def get_creatok_products(
    refresh: bool = False,
    query: str | None = None,
    source: str | None = None,
    auto_match: bool = False,
    db: Session = Depends(get_db),
):
    try:
        res = sync_and_list_products(db, refresh=refresh, query=query, source=source)
    except Exception as exc:  # noqa: BLE001
        raise HTTPException(status_code=400, detail=str(exc)) from exc

    if auto_match:
        matched_pieces: list[dict] = []
        unmatched_pieces: list[str] = []
        pieces = db.query(Piece).order_by(Piece.name.asc()).all()
        for piece in pieces:
            if piece.creatok_product_id:
                continue
            match = auto_match_piece_product(piece.name, res["products"])
            if match:
                piece.creatok_product_id = match["product_id"]
                piece.creatok_product_title = match["product_title"]
                matched_pieces.append(
                    {
                        "piece_id": piece.id,
                        "piece_name": piece.name,
                        "product_id": match["product_id"],
                        "product_title": match["product_title"],
                    }
                )
            else:
                unmatched_pieces.append(piece.name)
        if matched_pieces:
            db.commit()
        res["matched_pieces"] = matched_pieces
        res["unmatched_pieces"] = unmatched_pieces

    return res


@router.get("/creatok/music")
def get_creatok_music(query: str | None = None, db: Session = Depends(get_db)):
    return get_trending_and_searchable_music(db, query=query)


@router.get("/sheet/{variation_id}", response_class=PlainTextResponse)
def get_posting_sheet(variation_id: int, db: Session = Depends(get_db)):
    var = db.get(VideoVariation, variation_id)
    if var is None:
        raise HTTPException(status_code=404, detail="Variação não encontrada.")
    piece = db.get(Piece, var.piece_id)
    if piece is None:
        raise HTTPException(status_code=404, detail="Peça não encontrada.")
    slot = (
        db.query(ScheduleSlot)
        .filter(ScheduleSlot.variation_id == var.id)
        .order_by(ScheduleSlot.scheduled_at.asc())
        .first()
    )
    return build_posting_sheet(piece, var, slot)


@router.post("/send")
def deliver_videos(body: DeliverRequest, db: Session = Depends(get_db)):
    targets: list[tuple[VideoVariation, ScheduleSlot | None]] = []

    if body.slot_ids:
        for sid in body.slot_ids:
            slot = db.get(ScheduleSlot, sid)
            if slot:
                var = db.get(VideoVariation, slot.variation_id)
                if var:
                    targets.append((var, slot))
    elif body.variation_ids:
        for vid in body.variation_ids:
            var = db.get(VideoVariation, vid)
            if var:
                slot = (
                    db.query(ScheduleSlot)
                    .filter(ScheduleSlot.variation_id == var.id)
                    .order_by(ScheduleSlot.scheduled_at.asc())
                    .first()
                )
                targets.append((var, slot))
    else:
        slots = (
            db.query(ScheduleSlot)
            .filter(ScheduleSlot.status == "scheduled")
            .order_by(ScheduleSlot.scheduled_at.asc())
            .all()
        )
        for sl in slots:
            var = db.get(VideoVariation, sl.variation_id)
            if var and var.render_path:
                targets.append((var, sl))

    if not targets:
        raise HTTPException(status_code=400, detail="Nenhum vídeo renderizado selecionado para entrega.")

    delivered = []
    errors = []

    if body.channel == "all":
        channels = ["export", "telegram", "tiktok_draft"]
        if creatok_status(db).get("authenticated"):
            channels.append("creatok")
    else:
        channels = [body.channel]

    for var, slot in targets:
        entry: dict = {"variation_id": var.id, "channels": {}}
        for ch in channels:
            try:
                if ch == "export":
                    entry["channels"]["export"] = export_variation_package(
                        db, var, slot=slot, upload_to_drive=body.upload_to_drive
                    )
                elif ch == "telegram":
                    entry["channels"]["telegram"] = send_variation_to_telegram(db, var, slot=slot)
                elif ch == "tiktok_draft":
                    entry["channels"]["tiktok_draft"] = upload_variation_to_tiktok_drafts(
                        db, var, slot=slot
                    )
                elif ch == "creatok":
                    entry["channels"]["creatok"] = publish_variation_via_creatok(
                        db,
                        var,
                        slot=slot,
                        product_id=body.product_id,
                        product_title=body.product_title,
                        selected_music=body.selected_music,
                        publish_now=body.publish_now,
                    )
            except Exception as exc:  # noqa: BLE001
                errors.append({"variation_id": var.id, "channel": ch, "error": str(exc)})
        delivered.append(entry)

    return {"delivered": delivered, "errors": errors}


@router.get("/tiktok/connect")
def tiktok_connect(db: Session = Depends(get_db)):
    try:
        return build_oauth_authorize_url(db)
    except RuntimeError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc


@router.get("/tiktok/callback")
def tiktok_callback(code: str | None = None, error: str | None = None, db: Session = Depends(get_db)):
    if error or not code:
        raise HTTPException(status_code=400, detail=f"Autorização TikTok cancelada ou falhou: {error}")
    try:
        exchange_code_for_token(db, code)
    except Exception as exc:  # noqa: BLE001
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    return RedirectResponse(url="/#configuracoes?tiktok=connected")
