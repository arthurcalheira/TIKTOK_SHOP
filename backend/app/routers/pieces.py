from __future__ import annotations

import json
from pathlib import Path

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from app.config import get_settings
from app.database import get_db
from app.models import Piece, RawAsset
from app.schemas import PieceSplitRequest, PieceUpdateRequest
from app.services.drive_sync import download_drive_file
from app.services.planner import apply_edit_plan, generate_offline_plan, split_piece_into_groups
from app.services.preparer import prepare_pieces
from app.services.utils import safe_filename

router = APIRouter(prefix="/api/pieces", tags=["pieces"])


def _serialize_asset(a: RawAsset) -> dict:
    return {
        "id": a.id,
        "piece_id": a.piece_id,
        "drive_file_id": a.drive_file_id,
        "filename": a.filename,
        "media_type": a.media_type,
        "local_path": a.local_path,
        "storyboard_url": f"/api/media/storyboard/{a.id}" if a.storyboard_path and Path(a.storyboard_path).exists() else None,
        "duration_sec": a.duration_sec,
        "width": a.width,
        "height": a.height,
        "fps": a.fps,
        "is_hdr": a.is_hdr,
        "has_audio": a.has_audio,
        "has_speech": a.has_speech,
        "speech_ratio": a.speech_ratio,
        "transcript_text": a.transcript_text,
        "silences": json.loads(a.silences_json) if a.silences_json else [],
        "scene_group": a.scene_group,
        "status": a.status,
    }


def _serialize_piece(p: Piece) -> dict:
    assets = sorted(p.assets, key=lambda x: (x.filename, x.id))
    return {
        "id": p.id,
        "name": p.name,
        "slug": p.slug,
        "drive_folder_id": p.drive_folder_id,
        "drive_url": p.drive_url,
        "product_url": p.product_url,
        "product_hint": p.product_hint or p.name,
        "creatok_product_id": p.creatok_product_id,
        "creatok_product_title": p.creatok_product_title,
        "notes": p.notes,
        "status": p.status,
        "asset_count": len(assets),
        "video_count": sum(1 for a in assets if a.media_type == "video"),
        "prepared_count": sum(1 for a in assets if a.status == "prepared"),
        "variation_count": len(p.variations),
        "assets": [_serialize_asset(a) for a in assets],
        "created_at": p.created_at.isoformat() if p.created_at else None,
    }


@router.get("")
def list_pieces(include_split: bool = False, db: Session = Depends(get_db)):
    pieces = db.query(Piece).order_by(Piece.name.asc()).all()
    if not include_split:
        pieces = [
            p
            for p in pieces
            if not (p.status == "split" and not any(a.media_type in ("video", "image") for a in p.assets))
        ]
    return {"pieces": [_serialize_piece(p) for p in pieces]}


@router.get("/{piece_id}")
def get_piece(piece_id: int, db: Session = Depends(get_db)):
    piece = db.get(Piece, piece_id)
    if piece is None:
        raise HTTPException(status_code=404, detail="Peça não encontrada.")
    return _serialize_piece(piece)


@router.patch("/{piece_id}")
def update_piece(piece_id: int, body: PieceUpdateRequest, db: Session = Depends(get_db)):
    piece = db.get(Piece, piece_id)
    if piece is None:
        raise HTTPException(status_code=404, detail="Peça não encontrada.")
    if body.product_url is not None:
        piece.product_url = body.product_url.strip() or None
    if body.product_hint is not None:
        piece.product_hint = body.product_hint.strip() or piece.name
    if body.creatok_product_id is not None:
        piece.creatok_product_id = body.creatok_product_id.strip() or None
    if body.creatok_product_title is not None:
        piece.creatok_product_title = body.creatok_product_title.strip() or None
    if body.notes is not None:
        piece.notes = body.notes
    db.commit()
    db.refresh(piece)
    return _serialize_piece(piece)


@router.post("/{piece_id}/prepare")
def download_and_prepare_piece(
    piece_id: int,
    max_assets: int | None = None,
    enable_whisper: bool = True,
    db: Session = Depends(get_db),
):
    piece = db.get(Piece, piece_id)
    if piece is None:
        raise HTTPException(status_code=404, detail="Peça não encontrada.")

    settings = get_settings()
    assets = sorted(piece.assets, key=lambda x: x.id)
    if max_assets:
        assets = assets[:max_assets]

    downloaded = 0
    for asset in assets:
        if not asset.local_path or not Path(asset.local_path).exists():
            unique_name = f"{asset.drive_file_id[:10]}_{safe_filename(asset.filename)}"
            dest = settings.raw_dir / piece.slug / unique_name
            download_drive_file(asset.drive_file_id, dest)
            asset.local_path = str(dest)
            asset.status = "downloaded"
            downloaded += 1
    db.commit()

    prep = prepare_pieces(db, piece_ids=[piece.id], enable_whisper=enable_whisper)
    db.refresh(piece)
    return {
        "piece": _serialize_piece(piece),
        "downloaded": downloaded,
        **prep,
    }


@router.post("/{piece_id}/auto-plan")
def auto_plan_piece(piece_id: int, variations: int = 3, db: Session = Depends(get_db)):
    piece = db.get(Piece, piece_id)
    if piece is None:
        raise HTTPException(status_code=404, detail="Peça não encontrada.")
    bundle = generate_offline_plan(db, piece_ids=[piece.id], variations_per_piece=variations)
    res = apply_edit_plan(db, bundle)
    return res


@router.post("/{piece_id}/split")
def split_piece(piece_id: int, body: PieceSplitRequest, db: Session = Depends(get_db)):
    piece = db.get(Piece, piece_id)
    if piece is None:
        raise HTTPException(status_code=404, detail="Peça não encontrada.")
    try:
        res = split_piece_into_groups(
            db,
            source_piece=piece,
            groups=[g.model_dump() for g in body.groups],
            clear_old_variations=body.clear_old_variations,
        )
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    return res
