from __future__ import annotations

import csv
import io
import json
from collections import defaultdict
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from sqlalchemy.orm import Session

from app.config import get_settings
from app.models import MetricRecord, Piece, VideoVariation


def record_metric(db: Session, payload: dict[str, Any]) -> MetricRecord:
    """Persists a performance/sales metric record and refreshes analytics_summary.json."""
    var_id = payload.get("variation_id")
    if var_id:
        var = db.get(VideoVariation, var_id)
        if var:
            piece = db.get(Piece, var.piece_id)
            payload.setdefault("piece_name", piece.name if piece else "Peça")
            payload.setdefault("format_type", var.format_type)
            payload.setdefault("hook_text", var.hook_text)
            payload.setdefault("duration_sec", var.rendered_duration_sec)
            var.status = "posted"

    posted_at = payload.get("posted_at")
    if posted_at and payload.get("posted_hour") is None:
        if isinstance(posted_at, datetime):
            payload["posted_hour"] = posted_at.hour

    rec = MetricRecord(**payload)
    db.add(rec)
    db.commit()
    db.refresh(rec)
    write_analytics_summary(db)
    return rec


def import_tiktok_csv(db: Session, csv_text: str) -> dict[str, Any]:
    """Imports exported CSV metrics from TikTok Studio / Affiliate Center into MetricRecord."""
    reader = csv.DictReader(io.StringIO(csv_text))
    imported = 0

    def _int(row: dict[str, str], *keys: str) -> int:
        for k in keys:
            for rk, rv in row.items():
                if rk and rk.strip().lower() == k.lower() and rv:
                    clean = rv.replace(".", "").replace(",", "").replace("%", "").strip()
                    try:
                        return int(float(clean))
                    except ValueError:
                        pass
        return 0

    def _float(row: dict[str, str], *keys: str) -> float:
        for k in keys:
            for rk, rv in row.items():
                if rk and rk.strip().lower() == k.lower() and rv:
                    clean = rv.replace("R$", "").replace("%", "").replace(",", ".").strip()
                    try:
                        return float(clean)
                    except ValueError:
                        pass
        return 0.0

    def _str(row: dict[str, str], *keys: str, default: str = "") -> str:
        for k in keys:
            for rk, rv in row.items():
                if rk and rk.strip().lower() == k.lower() and rv:
                    return rv.strip()
        return default

    for row in reader:
        piece_name = _str(row, "piece_name", "peca", "produto", "product", "video title", "title", default="Peça")
        fmt = _str(row, "format_type", "formato", default="visual_tryon")
        hook = _str(row, "hook_text", "hook", "titulo")
        sound = _str(row, "sound_used", "som", "audio")
        hour_raw = _int(row, "posted_hour", "hora")

        rec = MetricRecord(
            piece_name=piece_name,
            format_type=fmt,
            hook_text=hook or None,
            posted_at=datetime.now(timezone.utc),
            posted_hour=hour_raw if 0 <= hour_raw <= 23 else None,
            duration_sec=_float(row, "duration_sec", "duracao", "duration") or None,
            sound_used=sound or None,
            views=_int(row, "views", "visualizacoes", "video views"),
            retention_3s_pct=_float(row, "retention_3s_pct", "retencao_3s", "3s retention"),
            avg_watch_sec=_float(row, "avg_watch_sec", "tempo_medio", "average watch time"),
            completion_pct=_float(row, "completion_pct", "conclusao", "watched full video"),
            likes=_int(row, "likes", "curtidas"),
            comments=_int(row, "comments", "comentarios"),
            shares=_int(row, "shares", "compartilhamentos"),
            saves=_int(row, "saves", "salvamentos"),
            product_clicks=_int(row, "product_clicks", "cliques_carrinho", "product clicks"),
            orders=_int(row, "orders", "pedidos", "vendas"),
            gmv_brl=_float(row, "gmv_brl", "gmv", "faturamento"),
            commission_brl=_float(row, "commission_brl", "comissao", "commission"),
            notes="Importado via CSV",
        )
        db.add(rec)
        imported += 1

    db.commit()
    summary = compute_analytics_summary(db)
    write_analytics_summary(db, summary=summary)
    return {"imported": imported, "summary": summary}


def compute_analytics_summary(db: Session) -> dict[str, Any]:
    """
    Aggregates views, 3s retention, cart clicks, orders, and GMV across formats,
    hooks, hours, and pieces to drive the Gemini Neon Feedback Loop.
    """
    records = db.query(MetricRecord).order_by(MetricRecord.created_at.desc()).all()
    if not records:
        return {
            "total_records": 0,
            "totals": {
                "views": 0,
                "product_clicks": 0,
                "orders": 0,
                "gmv_brl": 0.0,
                "commission_brl": 0.0,
                "avg_retention_3s_pct": 0.0,
                "ctr_pct": 0.0,
            },
            "top_formats": [],
            "top_hours": [],
            "top_hooks": [],
            "top_pieces": [],
            "creative_guidance_for_neon": [
                "Ainda sem histórico de vendas registrado — usar as regras base do Playbook Moda BR (alternar provador falado 21–35s com visual curto 8–12s nos picos 12:15, 15:30, 18:15, 20:15 e 21:45)."
            ],
        }

    total_views = sum(r.views for r in records)
    total_clicks = sum(r.product_clicks for r in records)
    total_orders = sum(r.orders for r in records)
    total_gmv = round(sum(r.gmv_brl for r in records), 2)
    total_comm = round(sum(r.commission_brl for r in records), 2)
    avg_ret = round(sum(r.retention_3s_pct for r in records) / len(records), 1)
    ctr = round((total_clicks / total_views * 100.0), 2) if total_views > 0 else 0.0

    by_format: dict[str, dict[str, Any]] = defaultdict(lambda: {"count": 0, "views": 0, "orders": 0, "gmv_brl": 0.0, "ret_sum": 0.0})
    by_hour: dict[int, dict[str, Any]] = defaultdict(lambda: {"count": 0, "views": 0, "orders": 0, "gmv_brl": 0.0})
    by_piece: dict[str, dict[str, Any]] = defaultdict(lambda: {"count": 0, "views": 0, "orders": 0, "gmv_brl": 0.0, "clicks": 0})

    for r in records:
        f = by_format[r.format_type]
        f["count"] += 1
        f["views"] += r.views
        f["orders"] += r.orders
        f["gmv_brl"] += r.gmv_brl
        f["ret_sum"] += r.retention_3s_pct

        if r.posted_hour is not None:
            h = by_hour[int(r.posted_hour)]
            h["count"] += 1
            h["views"] += r.views
            h["orders"] += r.orders
            h["gmv_brl"] += r.gmv_brl

        p = by_piece[r.piece_name]
        p["count"] += 1
        p["views"] += r.views
        p["orders"] += r.orders
        p["gmv_brl"] += r.gmv_brl
        p["clicks"] += r.product_clicks

    top_formats = sorted(
        [
            {
                "format_type": k,
                "videos": v["count"],
                "avg_views": round(v["views"] / v["count"], 1),
                "orders": v["orders"],
                "gmv_brl": round(v["gmv_brl"], 2),
                "avg_retention_3s_pct": round(v["ret_sum"] / v["count"], 1),
            }
            for k, v in by_format.items()
        ],
        key=lambda x: (x["gmv_brl"], x["orders"], x["avg_views"]),
        reverse=True,
    )

    top_hours = sorted(
        [
            {
                "hour": k,
                "label": f"{k:02d}:00",
                "videos": v["count"],
                "avg_views": round(v["views"] / v["count"], 1),
                "orders": v["orders"],
                "gmv_brl": round(v["gmv_brl"], 2),
            }
            for k, v in by_hour.items()
        ],
        key=lambda x: (x["gmv_brl"], x["orders"], x["avg_views"]),
        reverse=True,
    )

    top_hooks = [
        {
            "hook_text": r.hook_text,
            "piece_name": r.piece_name,
            "format_type": r.format_type,
            "views": r.views,
            "retention_3s_pct": r.retention_3s_pct,
            "orders": r.orders,
            "gmv_brl": round(r.gmv_brl, 2),
        }
        for r in sorted(
            [x for x in records if x.hook_text],
            key=lambda x: (x.gmv_brl, x.orders, x.retention_3s_pct, x.views),
            reverse=True,
        )[:8]
    ]

    top_pieces = sorted(
        [
            {
                "piece_name": k,
                "videos": v["count"],
                "views": v["views"],
                "product_clicks": v["clicks"],
                "orders": v["orders"],
                "gmv_brl": round(v["gmv_brl"], 2),
            }
            for k, v in by_piece.items()
        ],
        key=lambda x: (x["gmv_brl"], x["orders"], x["views"]),
        reverse=True,
    )[:10]

    guidance: list[str] = []
    if top_formats:
        best_f = top_formats[0]
        guidance.append(
            f"Formato campeão atual: '{best_f['format_type']}' "
            f"(GMV R$ {best_f['gmv_brl']:.2f}, {best_f['orders']} vendas, retenção 3s média {best_f['avg_retention_3s_pct']}%)."
        )
    if top_hours:
        best_hs = ", ".join(h["label"] for h in top_hours[:3])
        guidance.append(f"Melhores horários comprovados na conta da Fran: {best_hs}.")
    if top_hooks:
        guidance.append(
            f"Hook com maior tração: \"{top_hooks[0]['hook_text']}\" "
            f"({top_hooks[0]['views']} views, {top_hooks[0]['orders']} vendas) — replicar estrutura similar em novas peças."
        )
    if top_pieces:
        guidance.append(
            f"Peça destaque em conversão: {top_pieces[0]['piece_name']} — priorizar variações adicionais dessa modelagem."
        )

    return {
        "total_records": len(records),
        "totals": {
            "views": total_views,
            "product_clicks": total_clicks,
            "orders": total_orders,
            "gmv_brl": total_gmv,
            "commission_brl": total_comm,
            "avg_retention_3s_pct": avg_ret,
            "ctr_pct": ctr,
        },
        "top_formats": top_formats,
        "top_hours": top_hours,
        "top_hooks": top_hooks,
        "top_pieces": top_pieces,
        "creative_guidance_for_neon": guidance,
    }


def write_analytics_summary(
    db: Session,
    output_path: Path | None = None,
    summary: dict[str, Any] | None = None,
) -> Path:
    settings = get_settings()
    target = output_path or (settings.work_dir / "analytics_summary.json")
    target.parent.mkdir(parents=True, exist_ok=True)
    data = summary if summary is not None else compute_analytics_summary(db)
    target.write_text(json.dumps(data, ensure_ascii=False, indent=2), encoding="utf-8")
    return target
