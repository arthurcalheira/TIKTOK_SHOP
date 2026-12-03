from __future__ import annotations

from fastapi import APIRouter, Depends
from fastapi.responses import PlainTextResponse
from sqlalchemy.orm import Session

from app.config import REPO_ROOT, load_playbook_rules
from app.database import get_db
from app.schemas import SettingsUpdateRequest
from app.services.utils import get_all_runtime_settings, set_runtime_settings

router = APIRouter(tags=["settings"])


@router.get("/api/settings")
def read_settings(db: Session = Depends(get_db)):
    return {"values": get_all_runtime_settings(db)}


@router.put("/api/settings")
def update_settings(body: SettingsUpdateRequest, db: Session = Depends(get_db)):
    updated = set_runtime_settings(db, body.values)
    return {"values": updated}


@router.get("/api/docs/playbook", response_class=PlainTextResponse)
def read_playbook():
    p = REPO_ROOT / "docs" / "PLAYBOOK_TIKTOK_SHOP_MODA_BR.md"
    return p.read_text(encoding="utf-8") if p.exists() else ""


@router.get("/api/docs/fran-guide", response_class=PlainTextResponse)
def read_fran_guide():
    p = REPO_ROOT / "docs" / "GUIA_GRAVACAO_FRAN.md"
    return p.read_text(encoding="utf-8") if p.exists() else ""


@router.get("/api/docs/rules")
def read_rules():
    return load_playbook_rules()
