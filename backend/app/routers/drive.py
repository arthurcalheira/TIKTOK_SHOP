from __future__ import annotations

import json
from pathlib import Path

from fastapi import APIRouter, BackgroundTasks, Depends, HTTPException
from sqlalchemy.orm import Session

from app.database import SessionLocal, get_db
from app.schemas import DriveSyncRequest
from app.services.drive_sync import sync_drive_root
from app.services.preparer import prepare_pieces
from app.services.utils import write_manifest

router = APIRouter(prefix="/api/drive", tags=["drive"])


def _bg_prepare(piece_ids: list[int]) -> None:
    db = SessionLocal()
    try:
        prepare_pieces(db, piece_ids=piece_ids)
    finally:
        db.close()


@router.post("/sync")
def sync_drive(
    body: DriveSyncRequest,
    background_tasks: BackgroundTasks,
    db: Session = Depends(get_db),
):
    try:
        res = sync_drive_root(
            db,
            drive_url=body.drive_url,
            download_files=bool(body.download_files or body.prepare_assets),
            piece_filter=body.piece_filter,
            max_assets_per_piece=body.max_assets_per_piece,
        )
    except (ValueError, PermissionError, RuntimeError) as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc

    manifest_path = write_manifest(db)
    if body.prepare_assets and res["piece_ids"]:
        background_tasks.add_task(_bg_prepare, res["piece_ids"])

    return {
        **res,
        "prepare_queued": bool(body.prepare_assets and res["piece_ids"]),
        "manifest_path": str(manifest_path),
    }


@router.get("/manifest")
def get_manifest(db: Session = Depends(get_db)):
    path = write_manifest(db)
    return json.loads(Path(path).read_text(encoding="utf-8"))
