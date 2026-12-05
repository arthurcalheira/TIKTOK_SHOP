from __future__ import annotations

from datetime import datetime, timezone

from sqlalchemy import (
    Boolean,
    DateTime,
    Float,
    ForeignKey,
    Integer,
    String,
    Text,
)
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database import Base


def utcnow() -> datetime:
    return datetime.now(timezone.utc)


class Piece(Base):
    """Represents a clothing piece / Google Drive subfolder (e.g., 'Calça Aladim')."""

    __tablename__ = "pieces"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    name: Mapped[str] = mapped_column(String(255), nullable=False, index=True)
    slug: Mapped[str] = mapped_column(String(255), nullable=False, unique=True, index=True)
    drive_folder_id: Mapped[str | None] = mapped_column(String(128), nullable=True, unique=True)
    drive_url: Mapped[str | None] = mapped_column(String(512), nullable=True)
    product_url: Mapped[str | None] = mapped_column(String(512), nullable=True)
    product_hint: Mapped[str | None] = mapped_column(String(255), nullable=True)
    creatok_product_id: Mapped[str | None] = mapped_column(String(128), nullable=True)
    creatok_product_title: Mapped[str | None] = mapped_column(String(255), nullable=True)
    notes: Mapped[str | None] = mapped_column(Text, nullable=True)
    status: Mapped[str] = mapped_column(String(40), default="discovered")
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=utcnow, onupdate=utcnow
    )

    assets: Mapped[list[RawAsset]] = relationship(
        "RawAsset", back_populates="piece", cascade="all, delete-orphan"
    )
    variations: Mapped[list[VideoVariation]] = relationship(
        "VideoVariation", back_populates="piece", cascade="all, delete-orphan"
    )


class RawAsset(Base):
    """Raw .MOV / .JPG file ingested from Drive. Deduplicated strictly by drive_file_id."""

    __tablename__ = "raw_assets"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    piece_id: Mapped[int] = mapped_column(ForeignKey("pieces.id", ondelete="CASCADE"), index=True)
    drive_file_id: Mapped[str] = mapped_column(String(128), nullable=False, unique=True, index=True)
    filename: Mapped[str] = mapped_column(String(255), nullable=False)
    media_type: Mapped[str] = mapped_column(String(32), default="video")  # video | image
    local_path: Mapped[str | None] = mapped_column(String(512), nullable=True)
    storyboard_path: Mapped[str | None] = mapped_column(String(512), nullable=True)

    duration_sec: Mapped[float | None] = mapped_column(Float, nullable=True)
    width: Mapped[int | None] = mapped_column(Integer, nullable=True)
    height: Mapped[int | None] = mapped_column(Integer, nullable=True)
    fps: Mapped[float | None] = mapped_column(Float, nullable=True)
    is_hdr: Mapped[bool] = mapped_column(Boolean, default=False)
    has_audio: Mapped[bool] = mapped_column(Boolean, default=False)
    has_speech: Mapped[bool] = mapped_column(Boolean, default=False)
    speech_ratio: Mapped[float] = mapped_column(Float, default=0.0)

    transcript_text: Mapped[str | None] = mapped_column(Text, nullable=True)
    words_json: Mapped[str | None] = mapped_column(Text, nullable=True)
    silences_json: Mapped[str | None] = mapped_column(Text, nullable=True)
    scene_group: Mapped[str | None] = mapped_column(String(128), nullable=True)
    status: Mapped[str] = mapped_column(String(40), default="indexed")
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)

    piece: Mapped[Piece] = relationship("Piece", back_populates="assets")


class VideoVariation(Base):
    """A concrete planned/rendered variation for a piece (anti-repetition multi-variation)."""

    __tablename__ = "video_variations"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    piece_id: Mapped[int] = mapped_column(ForeignKey("pieces.id", ondelete="CASCADE"), index=True)
    variation_code: Mapped[str] = mapped_column(String(64), nullable=False)
    title: Mapped[str] = mapped_column(String(255), nullable=False)
    format_type: Mapped[str] = mapped_column(String(40), default="visual_tryon")
    audio_mode: Mapped[str] = mapped_column(String(40), default="mute_for_trending")
    remove_silences: Mapped[bool] = mapped_column(Boolean, default=False)
    subtitles_enabled: Mapped[bool] = mapped_column(Boolean, default=False)
    zoom_factor: Mapped[float] = mapped_column(Float, default=1.0)

    hook_text: Mapped[str | None] = mapped_column(String(255), nullable=True)
    hook_duration_sec: Mapped[float] = mapped_column(Float, default=2.8)
    hook_position: Mapped[str] = mapped_column(String(24), default="top")  # top (tripé) | center (espelho c/ celular na mão)
    overlay_phrase: Mapped[str | None] = mapped_column(String(255), nullable=True)
    cta_text: Mapped[str | None] = mapped_column(String(255), nullable=True)

    caption: Mapped[str] = mapped_column(Text, default="")
    hashtags_json: Mapped[str] = mapped_column(Text, default="[]")
    product_search_hint: Mapped[str | None] = mapped_column(String(255), nullable=True)
    suggested_sounds_json: Mapped[str] = mapped_column(Text, default="[]")
    creatok_music_json: Mapped[str | None] = mapped_column(Text, nullable=True)
    segments_json: Mapped[str] = mapped_column(Text, default="[]")
    creative_notes: Mapped[str | None] = mapped_column(Text, nullable=True)
    generated_by: Mapped[str] = mapped_column(String(64), default="gemini-neon-antigravity")

    render_path: Mapped[str | None] = mapped_column(String(512), nullable=True)
    thumb_path: Mapped[str | None] = mapped_column(String(512), nullable=True)
    ass_path: Mapped[str | None] = mapped_column(String(512), nullable=True)
    rendered_duration_sec: Mapped[float | None] = mapped_column(Float, nullable=True)

    status: Mapped[str] = mapped_column(String(40), default="planned", index=True)
    error_message: Mapped[str | None] = mapped_column(Text, nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=utcnow, onupdate=utcnow
    )

    piece: Mapped[Piece] = relationship("Piece", back_populates="variations")
    schedule_slots: Mapped[list[ScheduleSlot]] = relationship(
        "ScheduleSlot", back_populates="variation", cascade="all, delete-orphan"
    )
    metrics: Mapped[list[MetricRecord]] = relationship(
        "MetricRecord", back_populates="variation", cascade="all, delete-orphan"
    )


class ScheduleSlot(Base):
    """Smart Calendar slot (4-6 videos/day, Brazil peak hours, anti-repetition spacing)."""

    __tablename__ = "schedule_slots"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    variation_id: Mapped[int] = mapped_column(
        ForeignKey("video_variations.id", ondelete="CASCADE"), index=True
    )
    scheduled_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False, index=True)
    slot_label: Mapped[str] = mapped_column(String(80), default="Pico")
    status: Mapped[str] = mapped_column(String(40), default="scheduled", index=True)
    telegram_notified_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    tiktok_publish_id: Mapped[str | None] = mapped_column(String(128), nullable=True)
    creatok_job_id: Mapped[str | None] = mapped_column(String(128), nullable=True)
    creatok_music_title: Mapped[str | None] = mapped_column(String(255), nullable=True)
    exported_path: Mapped[str | None] = mapped_column(String(512), nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)

    variation: Mapped[VideoVariation] = relationship("VideoVariation", back_populates="schedule_slots")


class MetricRecord(Base):
    """Performance & Sales record that feeds back into Gemini Neon's future creative plans."""

    __tablename__ = "metric_records"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    variation_id: Mapped[int | None] = mapped_column(
        ForeignKey("video_variations.id", ondelete="SET NULL"), nullable=True, index=True
    )
    piece_name: Mapped[str] = mapped_column(String(255), nullable=False)
    format_type: Mapped[str] = mapped_column(String(40), default="visual_tryon")
    hook_text: Mapped[str | None] = mapped_column(String(255), nullable=True)
    posted_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    posted_hour: Mapped[int | None] = mapped_column(Integer, nullable=True)
    duration_sec: Mapped[float | None] = mapped_column(Float, nullable=True)
    sound_used: Mapped[str | None] = mapped_column(String(255), nullable=True)

    views: Mapped[int] = mapped_column(Integer, default=0)
    retention_3s_pct: Mapped[float] = mapped_column(Float, default=0.0)
    avg_watch_sec: Mapped[float] = mapped_column(Float, default=0.0)
    completion_pct: Mapped[float] = mapped_column(Float, default=0.0)
    likes: Mapped[int] = mapped_column(Integer, default=0)
    comments: Mapped[int] = mapped_column(Integer, default=0)
    shares: Mapped[int] = mapped_column(Integer, default=0)
    saves: Mapped[int] = mapped_column(Integer, default=0)
    product_clicks: Mapped[int] = mapped_column(Integer, default=0)
    orders: Mapped[int] = mapped_column(Integer, default=0)
    gmv_brl: Mapped[float] = mapped_column(Float, default=0.0)
    commission_brl: Mapped[float] = mapped_column(Float, default=0.0)
    notes: Mapped[str | None] = mapped_column(Text, nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)

    variation: Mapped[VideoVariation | None] = relationship("VideoVariation", back_populates="metrics")


class AppSetting(Base):
    """Key-value runtime settings editable from the Web Panel."""

    __tablename__ = "app_settings"

    key: Mapped[str] = mapped_column(String(128), primary_key=True)
    value: Mapped[str] = mapped_column(Text, default="")
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=utcnow, onupdate=utcnow
    )
