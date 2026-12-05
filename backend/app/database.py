from __future__ import annotations

from collections.abc import Generator

from sqlalchemy import create_engine, event
from sqlalchemy.orm import DeclarativeBase, Session, sessionmaker

from app.config import get_settings


class Base(DeclarativeBase):
    pass


def build_engine(db_url: str | None = None):
    url = db_url or f"sqlite:///{get_settings().db_path}"
    connect_args = {"check_same_thread": False, "timeout": 30} if url.startswith("sqlite") else {}
    eng = create_engine(url, connect_args=connect_args, future=True)
    if url.startswith("sqlite"):
        @event.listens_for(eng, "connect")
        def _set_sqlite_pragmas(dbapi_conn, _conn_record):
            cursor = dbapi_conn.cursor()
            cursor.execute("PRAGMA journal_mode=WAL")
            cursor.execute("PRAGMA busy_timeout=30000")
            cursor.close()
    return eng


engine = build_engine()
SessionLocal = sessionmaker(bind=engine, autoflush=False, autocommit=False, expire_on_commit=False)


def init_db(target_engine=None) -> None:
    import app.models  # noqa: F401
    from sqlalchemy import inspect, text

    eng = target_engine or engine
    Base.metadata.create_all(bind=eng)

    # Safe incremental schema migration for existing SQLite databases on VPS
    inspector = inspect(eng)
    migrations = {
        "pieces": [
            ("creatok_product_id", "VARCHAR(128)"),
            ("creatok_product_title", "VARCHAR(255)"),
        ],
        "schedule_slots": [
            ("creatok_job_id", "VARCHAR(128)"),
            ("creatok_music_title", "VARCHAR(255)"),
        ],
        "video_variations": [
            ("creatok_music_json", "TEXT"),
            ("hook_position", "VARCHAR(24) DEFAULT 'top'"),
        ],
    }
    with eng.begin() as conn:
        for table, cols in migrations.items():
            if not inspector.has_table(table):
                continue
            existing = {c["name"] for c in inspector.get_columns(table)}
            for col_name, col_type in cols:
                if col_name not in existing:
                    conn.execute(text(f"ALTER TABLE {table} ADD COLUMN {col_name} {col_type}"))


def get_db() -> Generator[Session, None, None]:
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()
