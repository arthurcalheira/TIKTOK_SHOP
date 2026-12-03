from __future__ import annotations

from fastapi import APIRouter, Depends, File, HTTPException, UploadFile
from sqlalchemy.orm import Session

from app.database import get_db
from app.models import MetricRecord
from app.schemas import MetricCreateRequest
from app.services.analytics import (
    compute_analytics_summary,
    import_tiktok_csv,
    record_metric,
    write_analytics_summary,
)

router = APIRouter(prefix="/api/analytics", tags=["analytics"])


@router.get("/summary")
def get_summary(db: Session = Depends(get_db)):
    summary = compute_analytics_summary(db)
    path = write_analytics_summary(db, summary=summary)
    return {**summary, "summary_path": str(path)}


@router.get("/records")
def list_records(db: Session = Depends(get_db)):
    rows = db.query(MetricRecord).order_by(MetricRecord.created_at.desc()).limit(200).all()
    return {
        "records": [
            {
                "id": r.id,
                "variation_id": r.variation_id,
                "piece_name": r.piece_name,
                "format_type": r.format_type,
                "hook_text": r.hook_text,
                "posted_at": r.posted_at.isoformat() if r.posted_at else None,
                "posted_hour": r.posted_hour,
                "duration_sec": r.duration_sec,
                "sound_used": r.sound_used,
                "views": r.views,
                "retention_3s_pct": r.retention_3s_pct,
                "avg_watch_sec": r.avg_watch_sec,
                "completion_pct": r.completion_pct,
                "likes": r.likes,
                "comments": r.comments,
                "shares": r.shares,
                "saves": r.saves,
                "product_clicks": r.product_clicks,
                "orders": r.orders,
                "gmv_brl": r.gmv_brl,
                "commission_brl": r.commission_brl,
                "notes": r.notes,
                "created_at": r.created_at.isoformat() if r.created_at else None,
            }
            for r in rows
        ]
    }


@router.post("/records")
def create_record(body: MetricCreateRequest, db: Session = Depends(get_db)):
    rec = record_metric(db, body.model_dump())
    return {"id": rec.id, "summary": compute_analytics_summary(db)}


@router.post("/import-csv")
async def upload_csv(file: UploadFile = File(...), db: Session = Depends(get_db)):
    content = (await file.read()).decode("utf-8-sig", errors="ignore")
    if not content.strip():
        raise HTTPException(status_code=400, detail="Arquivo CSV vazio.")
    return import_tiktok_csv(db, content)


@router.delete("/records/{record_id}")
def delete_record(record_id: int, db: Session = Depends(get_db)):
    rec = db.get(MetricRecord, record_id)
    if rec is None:
        raise HTTPException(status_code=404, detail="Registro não encontrado.")
    db.delete(rec)
    db.commit()
    write_analytics_summary(db)
    return {"deleted": record_id}
