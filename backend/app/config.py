from __future__ import annotations

from functools import lru_cache
from pathlib import Path
from typing import Any

import yaml
from pydantic_settings import BaseSettings, SettingsConfigDict

REPO_ROOT = Path(__file__).resolve().parents[2]


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=str(REPO_ROOT / ".env"),
        env_file_encoding="utf-8",
        extra="ignore",
    )

    app_host: str = "0.0.0.0"
    app_port: int = 8000
    panel_username: str = "admin"
    panel_password: str = ""
    data_dir: str = str(REPO_ROOT / "data")
    playbook_rules_path: str = str(REPO_ROOT / "config" / "playbook_rules.yaml")
    timezone: str = "America/Sao_Paulo"

    # Google Drive
    default_drive_folder_url: str = (
        "https://drive.google.com/drive/folders/1wQ633RlvdcPILcMXccUsZxTQ6ENfnH6x"
    )
    google_service_account_file: str = ""
    google_oauth_credentials_file: str = ""
    google_drive_output_folder_id: str = ""
    drive_poll_interval_minutes: int = 30

    # Local Transcription (faster-whisper)
    whisper_enabled: bool = True
    whisper_model: str = "medium"
    whisper_device: str = "cpu"
    whisper_compute_type: str = "int8"
    whisper_language: str = "pt"

    # Smart Scheduling
    posts_per_day: int = 5
    min_hours_between_same_piece: int = 36

    # Telegram Bot
    telegram_bot_token: str = ""
    telegram_chat_id: str = ""
    telegram_notify_minutes_before: int = 10

    # TikTok Content Posting API (Draft / Inbox Upload)
    tiktok_client_key: str = ""
    tiktok_client_secret: str = ""
    tiktok_redirect_uri: str = "http://localhost:8000/api/delivery/tiktok/callback"
    tiktok_tokens_file: str = str(REPO_ROOT / "data" / "tiktok_tokens.json")

    # CreatOK Official CLI (TikTok Shop Auto-Publish com Carrinho Laranja + Música + Agendamento 30d)
    creatok_connection_uid: str = ""
    creatok_auto_music_visuals: bool = True

    def resolve_path(self, raw: str) -> Path:
        p = Path(raw)
        if not p.is_absolute():
            p = (REPO_ROOT / p).resolve()
        return p

    @property
    def data_path(self) -> Path:
        p = self.resolve_path(self.data_dir)
        p.mkdir(parents=True, exist_ok=True)
        return p

    @property
    def raw_dir(self) -> Path:
        p = self.data_path / "raw"
        p.mkdir(parents=True, exist_ok=True)
        return p

    @property
    def work_dir(self) -> Path:
        p = self.data_path / "work"
        p.mkdir(parents=True, exist_ok=True)
        return p

    @property
    def storyboards_dir(self) -> Path:
        p = self.work_dir / "storyboards"
        p.mkdir(parents=True, exist_ok=True)
        return p

    @property
    def renders_dir(self) -> Path:
        p = self.data_path / "renders"
        p.mkdir(parents=True, exist_ok=True)
        return p

    @property
    def exports_dir(self) -> Path:
        p = self.data_path / "EDITADOS"
        p.mkdir(parents=True, exist_ok=True)
        return p

    @property
    def db_path(self) -> Path:
        return self.data_path / "tiktok_shop.db"

    @property
    def rules_path(self) -> Path:
        return self.resolve_path(self.playbook_rules_path)


@lru_cache(maxsize=1)
def get_settings() -> Settings:
    return Settings()


def load_playbook_rules(path: Path | None = None) -> dict[str, Any]:
    rules_file = path or get_settings().rules_path
    with open(rules_file, "r", encoding="utf-8") as f:
        return yaml.safe_load(f) or {}
