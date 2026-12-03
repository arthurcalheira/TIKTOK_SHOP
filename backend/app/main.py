from __future__ import annotations

import logging
from contextlib import asynccontextmanager

from apscheduler.schedulers.background import BackgroundScheduler
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles

from app.config import REPO_ROOT, get_settings
from app.database import SessionLocal, init_db
from app.routers import analytics, delivery, drive, pieces, schedule, settings as settings_router, variations
from app.services.delivery.telegram_bot import check_due_telegram_alerts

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
        return FileResponse(str(FRONTEND_DIR / "index.html"))
