from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

from app.database import SessionLocal, init_db
from app.models import Piece, ScheduleSlot, VideoVariation
from app.schemas import EditPlanBundle
from app.services.analytics import compute_analytics_summary, write_analytics_summary
from app.services.delivery.exporter import export_variation_package
from app.services.delivery.telegram_bot import send_telegram_text, send_variation_to_telegram
from app.services.delivery.tiktok_drafts import upload_variation_to_tiktok_drafts
from app.services.drive_sync import sync_drive_root
from app.services.editor import render_variation
from app.services.planner import apply_edit_plan, generate_offline_plan
from app.services.preparer import prepare_pieces
from app.services.scheduler import generate_smart_schedule
from app.services.utils import write_manifest
from app.services.watcher import get_unplanned_pieces, poll_drive_and_notify


def _print_json(data: dict) -> None:
    print(json.dumps(data, ensure_ascii=False, indent=2))


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        prog="tiktok-shop-cli",
        description="CLI de produção TikTok Shop (Fran Calheira — 100% Gemini Neon via Antigravity)",
    )
    sub = parser.add_subparsers(dest="command", required=True)

    # ingest
    p_ing = sub.add_parser("ingest", help="Sincroniza pastas/arquivos do Google Drive e prepara storyboards/transcrições")
    p_ing.add_argument("--drive-url", default=None, help="URL ou ID da pasta do Google Drive")
    p_ing.add_argument("--download", action="store_true", help="Baixar arquivos .MOV/.JPG localmente")
    p_ing.add_argument("--prepare", action="store_true", help="Baixar + rodar ffprobe + whisper + storyboards")
    p_ing.add_argument("--piece", default=None, help="Filtrar por nome parcial de uma peça")
    p_ing.add_argument("--max-assets", type=int, default=None, help="Limitar arquivos por peça")
    p_ing.add_argument("--no-whisper", action="store_true", help="Pular faster-whisper (apenas detecção de silêncio)")

    # prepare
    p_prep = sub.add_parser("prepare", help="Prepara assets já baixados (storyboards + transcrições + manifest.json)")
    p_prep.add_argument("--piece", default=None, help="Filtrar por nome parcial de peça")
    p_prep.add_argument("--force", action="store_true", help="Reprocessar mesmo se já preparado")
    p_prep.add_argument("--no-whisper", action="store_true", help="Pular faster-whisper")

    # pending (usado pela Automation do Gemini Neon para checar o que entrou de novo!)
    p_pend = sub.add_parser("pending", help="Sincroniza novidades do Drive (opcional) e lista peças sem variações ainda")
    p_pend.add_argument("--sync", action="store_true", help="Checar Drive e pré-preparar novidades antes de listar")
    p_pend.add_argument("--no-whisper", action="store_true", help="Pular faster-whisper ao pré-preparar")

    # watch-once
    sub.add_parser("watch-once", help="Executa 1 ciclo do vigia automático do Drive + alerta no Telegram")

    # notify-telegram
    p_nt = sub.add_parser("notify-telegram", help="Envia uma mensagem resumo no Telegram configurado")
    p_nt.add_argument("--message", required=True, help="Texto da notificação")

    # apply-plan
    p_plan = sub.add_parser("apply-plan", help="Importa edit_plan.json gerado pelo Gemini Neon, renderiza e agenda")
    p_plan.add_argument("--plan", required=True, help="Caminho do arquivo edit_plan.json")
    p_plan.add_argument("--render", action="store_true", help="Renderizar todas as variações importadas")
    p_plan.add_argument("--schedule", action="store_true", help="Agendar no Calendário Inteligente")
    p_plan.add_argument("--posts-per-day", type=int, default=None, help="Posts por dia (4 a 6)")

    # auto-plan
    p_auto = sub.add_parser("auto-plan", help="Gera plano heurístico offline (sem IA) de 3 variações/peça")
    p_auto.add_argument("--piece", default=None, help="Filtrar por nome parcial de peça")
    p_auto.add_argument("--variations", type=int, default=3, help="Variações por peça (padrão 3)")
    p_auto.add_argument("--render", action="store_true")
    p_auto.add_argument("--schedule", action="store_true")
    p_auto.add_argument("--posts-per-day", type=int, default=None)

    # render
    p_ren = sub.add_parser("render", help="Renderiza variações pendentes com FFmpeg + ASS")
    p_ren.add_argument("--variation-id", type=int, default=None)
    p_ren.add_argument("--all-planned", action="store_true")

    # schedule
    p_sch = sub.add_parser("schedule", help="Gera grade do Calendário Inteligente (4–6/dia)")
    p_sch.add_argument("--posts-per-day", type=int, default=None)
    p_sch.add_argument("--min-gap-hours", type=int, default=None)
    p_sch.add_argument("--start-date", default=None, help="YYYY-MM-DD")
    p_sch.add_argument("--reschedule", action="store_true")

    # deliver
    p_del = sub.add_parser("deliver", help="Entrega vídeos prontos via Export EDITADOS / Telegram / TikTok Rascunhos")
    p_del.add_argument("--channel", choices=["export", "telegram", "tiktok_draft", "all"], default="export")
    p_del.add_argument("--variation-id", type=int, default=None)
    p_del.add_argument("--upload-drive", action="store_true")

    # analytics-summary
    sub.add_parser("analytics-summary", help="Gera e imprime analytics_summary.json para o Feedback Loop")

    args = parser.parse_args(argv)
    init_db()
    db = SessionLocal()

    try:
        if args.command == "ingest":
            do_download = bool(args.download or args.prepare)
            res = sync_drive_root(
                db,
                drive_url=args.drive_url,
                download_files=do_download,
                piece_filter=args.piece,
                max_assets_per_piece=args.max_assets,
            )
            out = {"sync": res}
            if args.prepare:
                prep = prepare_pieces(
                    db,
                    piece_ids=res["piece_ids"],
                    enable_whisper=False if args.no_whisper else None,
                )
                out["prepare"] = prep
            else:
                out["manifest_path"] = str(write_manifest(db))
            out["analytics_summary_path"] = str(write_analytics_summary(db))
            _print_json(out)
            return 0

        if args.command == "prepare":
            piece_ids = None
            if args.piece:
                matches = db.query(Piece).filter(Piece.name.ilike(f"%{args.piece}%")).all()
                piece_ids = [p.id for p in matches]
            prep = prepare_pieces(
                db,
                piece_ids=piece_ids,
                enable_whisper=False if args.no_whisper else None,
                force=bool(args.force),
            )
            _print_json(prep)
            return 0

        if args.command == "pending":
            sync_info = None
            if args.sync:
                sync_info = sync_drive_root(db, download_files=True)
                unplanned_now = get_unplanned_pieces(db)
                pids_to_prep = [p["piece_id"] for p in unplanned_now if p["prepared_count"] < p["video_count"]]
                if pids_to_prep:
                    prepare_pieces(
                        db,
                        piece_ids=pids_to_prep,
                        enable_whisper=False if args.no_whisper else None,
                    )
            manifest_path = write_manifest(db)
            analytics_path = write_analytics_summary(db)
            pending_list = get_unplanned_pieces(db)
            _print_json(
                {
                    "pending_count": len(pending_list),
                    "pending_pieces": pending_list,
                    "manifest_path": str(manifest_path),
                    "analytics_summary_path": str(analytics_path),
                    "sync": sync_info,
                }
            )
            return 0

        if args.command == "watch-once":
            _print_json(poll_drive_and_notify(db, auto_prepare_new=True))
            return 0

        if args.command == "notify-telegram":
            sent = send_telegram_text(db, args.message)
            _print_json({"sent": sent})
            return 0

        if args.command == "apply-plan":
            plan_path = Path(args.plan)
            raw = json.loads(plan_path.read_text(encoding="utf-8"))
            bundle = EditPlanBundle.model_validate(raw)
            applied = apply_edit_plan(db, bundle)
            out: dict = {"applied": applied}
            if args.render:
                rendered = []
                for vid in applied["variation_ids"]:
                    v = render_variation(db, vid)
                    rendered.append({"variation_id": v.id, "render_path": v.render_path, "duration_sec": v.rendered_duration_sec})
                out["rendered"] = rendered
            if args.schedule:
                out["schedule"] = generate_smart_schedule(
                    db,
                    posts_per_day=args.posts_per_day,
                    variation_ids=applied["variation_ids"],
                )
            _print_json(out)
            return 0

        if args.command == "auto-plan":
            piece_ids = None
            if args.piece:
                matches = db.query(Piece).filter(Piece.name.ilike(f"%{args.piece}%")).all()
                piece_ids = [p.id for p in matches]
            bundle = generate_offline_plan(db, piece_ids=piece_ids, variations_per_piece=args.variations)
            applied = apply_edit_plan(db, bundle)
            out = {"applied": applied}
            if args.render:
                rendered = []
                for vid in applied["variation_ids"]:
                    v = render_variation(db, vid)
                    rendered.append({"variation_id": v.id, "render_path": v.render_path})
                out["rendered"] = rendered
            if args.schedule:
                out["schedule"] = generate_smart_schedule(
                    db,
                    posts_per_day=args.posts_per_day,
                    variation_ids=applied["variation_ids"],
                )
            _print_json(out)
            return 0

        if args.command == "render":
            ids = []
            if args.variation_id:
                ids = [args.variation_id]
            elif args.all_planned:
                ids = [v.id for v in db.query(VideoVariation).filter(VideoVariation.status == "planned").all()]
            rendered = []
            for vid in ids:
                v = render_variation(db, vid)
                rendered.append({"variation_id": v.id, "render_path": v.render_path, "duration_sec": v.rendered_duration_sec})
            _print_json({"rendered": rendered})
            return 0

        if args.command == "schedule":
            res = generate_smart_schedule(
                db,
                posts_per_day=args.posts_per_day,
                min_hours_between_same_piece=args.min_gap_hours,
                start_date_str=args.start_date,
                reschedule_existing=bool(args.reschedule),
            )
            _print_json(res)
            return 0

        if args.command == "deliver":
            q = db.query(VideoVariation)
            if args.variation_id:
                q = q.filter(VideoVariation.id == args.variation_id)
            else:
                q = q.filter(VideoVariation.status.in_(["ready", "approved", "scheduled"]))
            targets = q.all()
            results = []
            for var in targets:
                slot = (
                    db.query(ScheduleSlot)
                    .filter(ScheduleSlot.variation_id == var.id)
                    .order_by(ScheduleSlot.scheduled_at.asc())
                    .first()
                )
                item: dict = {"variation_id": var.id, "channels": {}}
                if args.channel in ("export", "all"):
                    item["channels"]["export"] = export_variation_package(
                        db, var, slot=slot, upload_to_drive=bool(args.upload_drive)
                    )
                if args.channel in ("telegram", "all"):
                    item["channels"]["telegram"] = send_variation_to_telegram(db, var, slot=slot)
                if args.channel in ("tiktok_draft", "all"):
                    item["channels"]["tiktok_draft"] = upload_variation_to_tiktok_drafts(db, var, slot=slot)
                results.append(item)
            _print_json({"delivered": results})
            return 0

        if args.command == "analytics-summary":
            summary = compute_analytics_summary(db)
            path = write_analytics_summary(db, summary=summary)
            _print_json({"path": str(path), "summary": summary})
            return 0

        return 1
    finally:
        db.close()


if __name__ == "__main__":
    sys.exit(main())
