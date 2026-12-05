from __future__ import annotations

import argparse
import json
import sys
from concurrent.futures import ThreadPoolExecutor, as_completed
from pathlib import Path

from app.database import SessionLocal, init_db
from app.models import Piece, ScheduleSlot, VideoVariation
from app.schemas import AssetSplitRequest, EditPlanBundle, PieceSplitRequest
from app.services.analytics import compute_analytics_summary, write_analytics_summary
from app.services.delivery.creatok_publisher import (
    auto_match_piece_product,
    creatok_status,
    get_trending_and_searchable_music,
    publish_variation_via_creatok,
    sync_and_list_products,
)
from app.services.delivery.exporter import export_variation_package
from app.services.delivery.telegram_bot import send_telegram_text, send_variation_to_telegram
from app.services.delivery.tiktok_drafts import upload_variation_to_tiktok_drafts
from app.services.drive_sync import sync_drive_root
from app.services.editor import render_variation
from app.services.planner import (
    apply_edit_plan,
    fix_muted_talking_variations,
    generate_offline_plan,
    split_asset_by_time,
    split_piece_into_groups,
)
from app.services.preparer import prepare_pieces
from app.services.scheduler import generate_smart_schedule
from app.services.utils import write_manifest
from app.services.watcher import get_unplanned_pieces, poll_drive_and_notify


def _print_json(data: dict) -> None:
    print(json.dumps(data, ensure_ascii=False, indent=2))


def _render_ids_parallel(variation_ids: list[int], workers: int = 2) -> tuple[list[dict], list[dict]]:
    """Renders multiple variations in parallel using isolated DB sessions (safe with SQLite WAL)."""
    if not variation_ids:
        return [], []
    eff_workers = max(1, min(int(workers or 1), len(variation_ids)))

    def _run_one(vid: int) -> dict:
        local_db = SessionLocal()
        try:
            v = render_variation(local_db, vid)
            return {
                "variation_id": v.id,
                "variation_code": v.variation_code,
                "render_path": v.render_path,
                "duration_sec": v.rendered_duration_sec,
            }
        finally:
            local_db.close()

    rendered: list[dict] = []
    errors: list[dict] = []
    if eff_workers == 1:
        for vid in variation_ids:
            try:
                rendered.append(_run_one(vid))
            except Exception as exc:  # noqa: BLE001
                errors.append({"variation_id": vid, "error": str(exc)})
        return rendered, errors

    with ThreadPoolExecutor(max_workers=eff_workers) as pool:
        fut_map = {pool.submit(_run_one, vid): vid for vid in variation_ids}
        for fut in as_completed(fut_map):
            vid = fut_map[fut]
            try:
                rendered.append(fut.result())
            except Exception as exc:  # noqa: BLE001
                errors.append({"variation_id": vid, "error": str(exc)})

    rendered.sort(key=lambda item: item["variation_id"])
    return rendered, errors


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
    p_plan.add_argument("--workers", type=int, default=2, help="Renderizações paralelas (padrão 2)")
    p_plan.add_argument("--schedule", action="store_true", help="Agendar no Calendário Inteligente")
    p_plan.add_argument("--posts-per-day", type=int, default=None, help="Posts por dia (4 a 6)")

    # auto-plan
    p_auto = sub.add_parser("auto-plan", help="Gera plano heurístico offline (sem IA) de 3 variações/peça")
    p_auto.add_argument("--piece", default=None, help="Filtrar por nome parcial de peça")
    p_auto.add_argument("--variations", type=int, default=3, help="Variações por peça (padrão 3)")
    p_auto.add_argument("--render", action="store_true")
    p_auto.add_argument("--workers", type=int, default=2, help="Renderizações paralelas (padrão 2)")
    p_auto.add_argument("--schedule", action="store_true")
    p_auto.add_argument("--posts-per-day", type=int, default=None)

    # render
    p_ren = sub.add_parser("render", help="Renderiza/re-renderiza variações com FFmpeg + Estilo D da Fran")
    p_ren.add_argument("--variation-id", type=int, default=None)
    p_ren.add_argument("--all-planned", action="store_true", help="Renderiza apenas variações com status planned/error")
    p_ren.add_argument("--all", action="store_true", help="Re-renderiza TODAS as variações existentes com o novo estilo")
    p_ren.add_argument("--piece", default=None, help="Filtrar por nome parcial de peça ao renderizar")
    p_ren.add_argument("--workers", type=int, default=2, help="Renderizações paralelas (padrão 2)")

    # schedule
    p_sch = sub.add_parser("schedule", help="Gera ou limpa a grade do Calendário Inteligente (4–6/dia)")
    p_sch.add_argument("--posts-per-day", type=int, default=None)
    p_sch.add_argument("--min-gap-hours", type=int, default=None)
    p_sch.add_argument("--start-date", default=None, help="YYYY-MM-DD")
    p_sch.add_argument("--reschedule", action="store_true")
    p_sch.add_argument("--clear", action="store_true", help="Desagenda TODOS os slots do calendário sem apagar vídeos")

    # deliver
    p_del = sub.add_parser("deliver", help="Entrega/agenda vídeos via Export EDITADOS, Telegram, TikTok Rascunhos ou CreatOK Shop")
    p_del.add_argument("--channel", choices=["export", "telegram", "tiktok_draft", "creatok", "all"], default="export")
    p_del.add_argument("--variation-id", type=int, default=None)
    p_del.add_argument("--upload-drive", action="store_true")
    p_del.add_argument("--publish-now", action="store_true", help="No CreatOK, publica imediatamente em vez de agendar")
    p_del.add_argument("--product-id", default=None, help="Override opcional de product_id do carrinho CreatOK")
    p_del.add_argument("--product-title", default=None, help="Override opcional de product_title do carrinho CreatOK")

    # creatok-status
    sub.add_parser("creatok-status", help="Verifica instalação, login e contas TikTok Shop conectadas no CreatOK CLI")

    # creatok-products
    p_cp = sub.add_parser("creatok-products", help="Lista produtos publicáveis da vitrine TikTok Shop e faz auto-match com peças")
    p_cp.add_argument("--refresh", action="store_true", help="Dispara sync da vitrine antes de listar")
    p_cp.add_argument("--query", default=None, help="Filtro de busca por nome do produto")
    p_cp.add_argument("--source", default=None, help="Fonte opcional (ex: showcase)")
    p_cp.add_argument("--auto-match", action="store_true", help="Vincula automaticamente peças sem produto ao carrinho correspondente")

    # creatok-music
    p_cm = sub.add_parser("creatok-music", help="Lista músicas oficiais selecionáveis do TikTok Shop + Radar TokChart Brasil")
    p_cm.add_argument("--query", default=None, help="Busca específica na biblioteca oficial do TikTok Shop (região BR)")

    # fix-audio
    p_fa = sub.add_parser("fix-audio", help="Corrige variações marcadas como mudas onde a Fran está falando na câmera")
    p_fa.add_argument("--render", action="store_true", help="Re-renderiza automaticamente apenas os vídeos corrigidos")
    p_fa.add_argument("--workers", type=int, default=2, help="Renderizações paralelas (padrão 2)")

    # split-piece
    p_sp = sub.add_parser(
        "split-piece",
        help="Divide uma pasta do Drive com várias roupas (ex: Silva Braz) em peças independentes no banco",
    )
    p_sp.add_argument("--piece", required=True, help="Nome (ou parte do nome) da pasta original, ex: 'Silva Braz'")
    p_sp.add_argument("--plan", required=True, help="Caminho do JSON de grupos ({groups: [{piece_name, asset_ids}]})")
    p_sp.add_argument(
        "--keep-old-variations",
        action="store_true",
        help="Mantém variações antigas misturadas da pasta original (padrão: limpa as não postadas)",
    )

    # split-asset
    p_sa = sub.add_parser(
        "split-asset",
        help="Corta 1 vídeo bruto que tem 2+ peças diferentes (ex: 2 calças no mesmo vídeo) em peças separadas",
    )
    p_sa.add_argument("--asset-id", type=int, required=True, help="ID do RawAsset a ser cortado")
    p_sa.add_argument(
        "--plan",
        required=True,
        help="Caminho do JSON de partes ({parts: [{piece_name, start_sec, end_sec}]})",
    )
    p_sa.add_argument("--no-prepare", action="store_true", help="Não rodar storyboard/Whisper automaticamente nas partes")
    p_sa.add_argument("--no-whisper", action="store_true", help="Pular Whisper ao preparar as partes")
    p_sa.add_argument("--keep-old-variations", action="store_true", help="Não limpar variações antigas da peça original")

    # retranscribe
    p_rt = sub.add_parser(
        "retranscribe",
        help="Re-transcreve vídeos falados com Whisper medium + glossário de moda BR e opcionalmente re-renderiza",
    )
    p_rt.add_argument("--piece", default=None, help="Filtrar por nome parcial de peça")
    p_rt.add_argument("--render", action="store_true", help="Re-renderiza as variações faladas com novas legendas e cortes suaves")
    p_rt.add_argument("--workers", type=int, default=2, help="Renderizações paralelas (padrão 2)")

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
                rendered, errors = _render_ids_parallel(applied["variation_ids"], workers=args.workers)
                out["rendered"] = rendered
                out["errors"] = errors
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
                rendered, errors = _render_ids_parallel(applied["variation_ids"], workers=args.workers)
                out["rendered"] = rendered
                out["errors"] = errors
            if args.schedule:
                out["schedule"] = generate_smart_schedule(
                    db,
                    posts_per_day=args.posts_per_day,
                    variation_ids=applied["variation_ids"],
                )
            _print_json(out)
            return 0

        if args.command == "render":
            q = db.query(VideoVariation)
            if args.piece:
                matching_pids = [p.id for p in db.query(Piece).filter(Piece.name.ilike(f"%{args.piece}%")).all()]
                q = q.filter(VideoVariation.piece_id.in_(matching_pids or [-1]))
            if args.variation_id:
                ids = [args.variation_id]
            elif args.all:
                ids = [v.id for v in q.order_by(VideoVariation.id.asc()).all()]
            elif args.all_planned:
                ids = [
                    v.id
                    for v in q.filter(VideoVariation.status.in_(["planned", "error"]))
                    .order_by(VideoVariation.id.asc())
                    .all()
                ]
            else:
                ids = []
            rendered, errors = _render_ids_parallel(ids, workers=args.workers)
            _print_json({"rendered_count": len(rendered), "rendered": rendered, "errors": errors})
            return 0

        if args.command == "schedule":
            if args.clear:
                slots = db.query(ScheduleSlot).all()
                removed = 0
                creatok_jobs = 0
                for sl in slots:
                    if sl.creatok_job_id:
                        creatok_jobs += 1
                    var = db.get(VideoVariation, sl.variation_id)
                    if var and var.status in ("scheduled", "delivered", "approved", "posted"):
                        var.status = "ready" if var.render_path else "planned"
                    db.delete(sl)
                    removed += 1
                db.commit()
                _print_json({"cleared_count": removed, "creatok_jobs_present": creatok_jobs})
                return 0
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
            errors = []
            include_creatok_in_all = args.channel == "all" and bool(creatok_status(db).get("authenticated"))
            for var in targets:
                slot = (
                    db.query(ScheduleSlot)
                    .filter(ScheduleSlot.variation_id == var.id)
                    .order_by(ScheduleSlot.scheduled_at.asc())
                    .first()
                )
                item: dict = {"variation_id": var.id, "channels": {}}
                if args.channel in ("export", "all"):
                    try:
                        item["channels"]["export"] = export_variation_package(
                            db, var, slot=slot, upload_to_drive=bool(args.upload_drive)
                        )
                    except Exception as exc:  # noqa: BLE001
                        errors.append({"variation_id": var.id, "channel": "export", "error": str(exc)})
                if args.channel in ("telegram", "all"):
                    try:
                        item["channels"]["telegram"] = send_variation_to_telegram(db, var, slot=slot)
                    except Exception as exc:  # noqa: BLE001
                        errors.append({"variation_id": var.id, "channel": "telegram", "error": str(exc)})
                if args.channel in ("tiktok_draft", "all"):
                    try:
                        item["channels"]["tiktok_draft"] = upload_variation_to_tiktok_drafts(db, var, slot=slot)
                    except Exception as exc:  # noqa: BLE001
                        errors.append({"variation_id": var.id, "channel": "tiktok_draft", "error": str(exc)})
                if args.channel == "creatok" or include_creatok_in_all:
                    if not args.variation_id and slot and slot.status in ("scheduled_creatok", "posted"):
                        item["channels"]["creatok"] = {"skipped": True, "reason": f"slot já {slot.status}"}
                    else:
                        try:
                            item["channels"]["creatok"] = publish_variation_via_creatok(
                                db,
                                var,
                                slot=slot,
                                product_id=args.product_id,
                                product_title=args.product_title,
                                publish_now=bool(args.publish_now),
                            )
                        except Exception as exc:  # noqa: BLE001
                            errors.append({"variation_id": var.id, "channel": "creatok", "error": str(exc)})
                results.append(item)
            _print_json({"delivered": results, "errors": errors})
            return 0

        if args.command == "creatok-status":
            _print_json(creatok_status(db))
            return 0

        if args.command == "creatok-products":
            res = sync_and_list_products(
                db,
                refresh=bool(args.refresh),
                query=args.query,
                source=args.source,
            )
            if args.auto_match:
                matched_pieces = []
                unmatched_pieces = []
                for piece in db.query(Piece).order_by(Piece.name.asc()).all():
                    if piece.status == "split" and len(piece.assets) == 0:
                        continue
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
            _print_json(res)
            return 0

        if args.command == "creatok-music":
            _print_json(get_trending_and_searchable_music(db, query=args.query))
            return 0

        if args.command == "fix-audio":
            fixed = fix_muted_talking_variations(db)
            out: dict = {"fixed_count": len(fixed), "fixed": fixed}
            if args.render and fixed:
                ids = [item["variation_id"] for item in fixed]
                rendered, errors = _render_ids_parallel(ids, workers=args.workers)
                out["rendered_count"] = len(rendered)
                out["rendered"] = rendered
                out["errors"] = errors
            _print_json(out)
            return 0

        if args.command == "split-piece":
            matches = (
                db.query(Piece)
                .filter(Piece.name.ilike(f"%{args.piece.strip()}%"))
                .order_by(Piece.id.asc())
                .all()
            )
            if not matches:
                _print_json({"error": f"Nenhuma peça encontrada com '{args.piece}'."})
                return 1
            # Prefer exact match (case-insensitive) or original Drive folder container
            source_piece = next(
                (p for p in matches if p.name.strip().lower() == args.piece.strip().lower()),
                next((p for p in matches if p.drive_folder_id), matches[0]),
            )
            raw = json.loads(Path(args.plan).read_text(encoding="utf-8"))
            req = PieceSplitRequest.model_validate(raw)
            res = split_piece_into_groups(
                db,
                source_piece=source_piece,
                groups=[g.model_dump() for g in req.groups],
                clear_old_variations=not bool(args.keep_old_variations),
            )
            _print_json(res)
            return 0

        if args.command == "split-asset":
            raw = json.loads(Path(args.plan).read_text(encoding="utf-8"))
            req = AssetSplitRequest.model_validate(raw)
            res = split_asset_by_time(
                db,
                asset_id=int(args.asset_id),
                parts=[p.model_dump() for p in req.parts],
                clear_old_variations=not bool(args.keep_old_variations),
                prepare_new=not bool(args.no_prepare),
                enable_whisper=False if args.no_whisper else None,
            )
            _print_json(res)
            return 0

        if args.command == "retranscribe":
            from sqlalchemy import or_
            from app.models import RawAsset
            from app.services.transcriber import serialize_silences, serialize_words, transcribe_video

            # Also include any asset referenced by existing clean_voice variations (auto-recovers if a previous run failed!)
            voice_asset_ids: set[int] = set()
            for v in db.query(VideoVariation).filter(VideoVariation.audio_mode == "clean_voice").all():
                for seg in json.loads(v.segments_json or "[]"):
                    if "asset_id" in seg:
                        voice_asset_ids.add(int(seg["asset_id"]))

            speech_cond = RawAsset.has_speech.is_(True)
            if voice_asset_ids:
                speech_cond = or_(speech_cond, RawAsset.id.in_(sorted(voice_asset_ids)))

            q = db.query(RawAsset).filter(
                RawAsset.media_type == "video",
                RawAsset.has_audio.is_(True),
                RawAsset.local_path.isnot(None),
                speech_cond,
            )
            if args.piece:
                matches = db.query(Piece).filter(Piece.name.ilike(f"%{args.piece.strip()}%")).all()
                piece_ids_filter = [p.id for p in matches]
                q = q.filter(RawAsset.piece_id.in_(piece_ids_filter or [-1]))

            targets = q.order_by(RawAsset.piece_id.asc(), RawAsset.id.asc()).all()
            updated_assets: list[dict] = []
            retranscribe_errors: list[dict] = []
            touched_piece_ids: set[int] = set()
            total_targets = len(targets)

            for idx_t, asset in enumerate(targets, start=1):
                local = Path(asset.local_path)
                if not local.exists():
                    continue
                piece = db.get(Piece, asset.piece_id)
                p_label = piece.name if piece else f"Peça #{asset.piece_id}"
                print(
                    f"[retranscribe {idx_t}/{total_targets}] {p_label} ({asset.filename})...",
                    file=sys.stderr,
                    flush=True,
                )
                try:
                    tr = transcribe_video(
                        local,
                        duration_sec=float(asset.duration_sec or 0.0),
                        has_audio=bool(asset.has_audio),
                        enable_whisper=True,
                        context_hint=piece.name if piece else None,
                    )
                    if tr.whisper_error:
                        retranscribe_errors.append({"asset_id": asset.id, "error": tr.whisper_error})
                        continue
                    asset.transcript_text = tr.text
                    asset.words_json = serialize_words(tr.words)
                    asset.silences_json = serialize_silences(tr.silences)
                    asset.has_speech = tr.has_speech
                    asset.speech_ratio = tr.speech_ratio
                    db.commit()
                    touched_piece_ids.add(asset.piece_id)
                    updated_assets.append(
                        {
                            "asset_id": asset.id,
                            "piece_name": p_label,
                            "filename": asset.filename,
                            "words": len(tr.words),
                        }
                    )
                except Exception as exc:  # noqa: BLE001
                    retranscribe_errors.append({"asset_id": asset.id, "error": str(exc)})

            manifest_path = write_manifest(db)
            out: dict = {
                "retranscribed_count": len(updated_assets),
                "assets": updated_assets,
                "errors": retranscribe_errors,
                "manifest_path": str(manifest_path),
            }
            if args.render and touched_piece_ids:
                from app.services.transcriber import unload_whisper_model

                unload_whisper_model()
                var_q = db.query(VideoVariation).filter(
                    VideoVariation.piece_id.in_(sorted(touched_piece_ids)),
                    VideoVariation.audio_mode == "clean_voice",
                )
                var_ids = [v.id for v in var_q.order_by(VideoVariation.id.asc()).all()]
                print(
                    f"[retranscribe] Re-renderizando {len(var_ids)} vídeo(s) falados com {args.workers} workers...",
                    file=sys.stderr,
                    flush=True,
                )
                rendered, render_errors = _render_ids_parallel(var_ids, workers=args.workers)
                out["rendered_count"] = len(rendered)
                out["rendered"] = rendered
                out["render_errors"] = render_errors
            _print_json(out)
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
