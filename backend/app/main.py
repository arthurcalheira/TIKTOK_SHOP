from __future__ import annotations

import base64
import logging
import secrets
from contextlib import asynccontextmanager

from apscheduler.schedulers.background import BackgroundScheduler
from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse, Response
from fastapi.staticfiles import StaticFiles

from app.config import REPO_ROOT, get_settings
from app.database import SessionLocal, init_db
from app.routers import analytics, delivery, drive, pieces, schedule, settings as settings_router, variations
from app.services.delivery.telegram_bot import check_due_telegram_alerts
from app.services.utils import get_runtime_setting
from app.services.watcher import poll_drive_and_notify

logger = logging.getLogger(__name__)
bg_scheduler = BackgroundScheduler()


def _telegram_poll_job() -> None:
    db = SessionLocal()
    try:
        sent = check_due_telegram_alerts(db)
        if sent:
            logger.info("Enviados %s alertas agendados no Telegram.", sent)
    except Exception as exc:  # noqa: BLE001
        logger.warning("Erro no job do Telegram: %s", exc)
    finally:
        db.close()


def _drive_watcher_job() -> None:
    db = SessionLocal()
    try:
        res = poll_drive_and_notify(db, auto_prepare_new=True)
        if res.get("changed"):
            logger.info(
                "Vigia Drive detectou novidades: %s (notified=%s)",
                res.get("new_pieces"),
                res.get("notified"),
            )
    except Exception as exc:  # noqa: BLE001
        logger.warning("Erro no vigia automático do Drive: %s", exc)
    finally:
        db.close()


@asynccontextmanager
async def lifespan(_app: FastAPI):
    init_db()
    if not bg_scheduler.running:
        bg_scheduler.add_job(
            _telegram_poll_job,
            "interval",
            seconds=60,
            id="telegram_due_alerts",
            replace_existing=True,
        )
        db = SessionLocal()
        try:
            poll_mins = int(
                get_runtime_setting(
                    db, "drive_poll_interval_minutes", str(get_settings().drive_poll_interval_minutes)
                )
                or "0"
            )
        finally:
            db.close()
        if poll_mins > 0:
            bg_scheduler.add_job(
                _drive_watcher_job,
                "interval",
                minutes=max(5, poll_mins),
                id="drive_watcher",
                replace_existing=True,
                max_instances=1,
            )
        bg_scheduler.start()
    try:
        yield
    finally:
        if bg_scheduler.running:
            bg_scheduler.shutdown(wait=False)


app = FastAPI(
    title="Fran Calheira — TikTok Shop Studio",
    version="1.0.0",
    description="Pipeline automatizado de edição, revisão em lote, calendário 4–6/dia e entrega para TikTok Shop Brasil (100% Gemini Neon via Antigravity).",
    lifespan=lifespan,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.middleware("http")
async def optional_basic_auth(request: Request, call_next):
    """Protects the Web Panel and API when PANEL_PASSWORD is configured (recommended on a VPS)."""
    s = get_settings()
    if not s.panel_password or request.url.path in ("/api/health", "/api/delivery/tiktok/callback"):
        return await call_next(request)

    auth_header = request.headers.get("Authorization", "")
    if auth_header.startswith("Basic "):
        try:
            decoded = base64.b64decode(auth_header.split(" ", 1)[1]).decode("utf-8")
            user, pwd = decoded.split(":", 1)
            if secrets.compare_digest(user, s.panel_username) and secrets.compare_digest(
                pwd, s.panel_password
            ):
                return await call_next(request)
        except Exception:  # noqa: BLE001
            pass

    return Response(
        status_code=401,
        headers={"WWW-Authenticate": 'Basic realm="Fran TikTok Shop Studio"'},
        content="Autenticação necessária.",
    )

@app.middleware("http")
async def no_cache_frontend(request: Request, call_next):
    response = await call_next(request)
    if request.url.path == "/" or request.url.path.startswith("/static/"):
        response.headers["Cache-Control"] = "no-store, no-cache, must-revalidate, max-age=0"
        response.headers["Pragma"] = "no-cache"
    return response


app.include_router(drive.router)
app.include_router(pieces.router)
app.include_router(variations.router)
app.include_router(schedule.router)
app.include_router(delivery.router)
app.include_router(analytics.router)
app.include_router(settings_router.router)


@app.get("/api/health")
def health():
    s = get_settings()
    return {
        "status": "ok",
        "creator": "Fran Calheira",
        "timezone": s.timezone,
        "engine": "100% Gemini Neon via Antigravity + FFmpeg",
    }


FRONTEND_DIR = REPO_ROOT / "frontend"
if FRONTEND_DIR.exists():
    app.mount("/static", StaticFiles(directory=str(FRONTEND_DIR)), name="static")

    @app.get("/")
    def serve_index():
        return FileResponse(
            str(FRONTEND_DIR / "index.html"),
            headers={"Cache-Control": "no-store, no-cache, must-revalidate, max-age=0"},
        )
