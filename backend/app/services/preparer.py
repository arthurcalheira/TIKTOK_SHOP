from __future__ import annotations

import json
import logging
import subprocess
from dataclasses import dataclass
from pathlib import Path
from typing import Any

from PIL import Image, ImageDraw, ImageFont
from sqlalchemy.orm import Session

from app.config import get_settings
from app.models import Piece, RawAsset
from app.services.transcriber import serialize_silences, serialize_words, transcribe_video
from app.services.utils import write_manifest

logger = logging.getLogger(__name__)


@dataclass
class MediaProbe:
    duration_sec: float
    width: int
    height: int
    fps: float
    is_hdr: bool
    has_audio: bool


def probe_media(media_path: Path) -> MediaProbe:
    """Runs ffprobe to detect resolution, rotation, FPS, audio stream, and iPhone HDR transfer."""
    cmd = [
        "ffprobe",
        "-v",
        "quiet",
        "-print_format",
        "json",
        "-show_format",
        "-show_streams",
        str(media_path),
    ]
    proc = subprocess.run(cmd, capture_output=True, text=True, check=True)
    data = json.loads(proc.stdout or "{}")

    streams = data.get("streams", [])
    vstream = next((s for s in streams if s.get("codec_type") == "video"), None)
    astream = next((s for s in streams if s.get("codec_type") == "audio"), None)

    duration = float((data.get("format") or {}).get("duration") or 0.0)
    if duration <= 0 and vstream:
        duration = float(vstream.get("duration") or 0.0)

    width = int(vstream.get("width") or 0) if vstream else 0
    height = int(vstream.get("height") or 0) if vstream else 0

    # Account for iPhone rotation metadata so width/height reflect visual orientation
    rotation = 0
    if vstream:
        tags = vstream.get("tags") or {}
        if "rotate" in tags:
            try:
                rotation = int(float(tags["rotate"]))
            except ValueError:
                rotation = 0
        for sd in vstream.get("side_data_list") or []:
            if "rotation" in sd:
                try:
                    rotation = int(float(sd["rotation"]))
                except ValueError:
                    pass
    if abs(rotation) in (90, 270) and width > height:
        width, height = height, width

    fps = 30.0
    if vstream:
        rate_str = vstream.get("avg_frame_rate") or vstream.get("r_frame_rate") or "30/1"
        try:
            num, den = rate_str.split("/")
            fps = round(float(num) / max(float(den), 1.0), 2)
        except Exception:  # noqa: BLE001
            fps = 30.0

    is_hdr = False
    if vstream:
        transfer = (vstream.get("color_transfer") or "").lower()
        primaries = (vstream.get("color_primaries") or "").lower()
        side_types = " ".join(
            str(sd.get("side_data_type") or "").lower()
            for sd in (vstream.get("side_data_list") or [])
        )
        if (
            transfer in {"arib-std-b67", "smpte2084"}
            or primaries == "bt2020"
            or "dolby vision" in side_types
            or "mastering display" in side_types
        ):
            is_hdr = True

    return MediaProbe(
        duration_sec=round(duration, 3),
        width=width,
        height=height,
        fps=fps,
        is_hdr=is_hdr,
        has_audio=astream is not None,
    )


def _load_font(size: int) -> ImageFont.FreeTypeFont | ImageFont.ImageFont:
    candidates = [
        "/usr/share/fonts/truetype/lato/Lato-Bold.ttf",
        "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf",
        "/usr/share/fonts/truetype/liberation/LiberationSans-Bold.ttf",
        "C:/Windows/Fonts/segoeuib.ttf",
        "C:/Windows/Fonts/arialbd.ttf",
        "/System/Library/Fonts/Helvetica.ttc",
        "/Library/Fonts/Arial Bold.ttf",
    ]
    for path in candidates:
        if Path(path).exists():
            try:
                return ImageFont.truetype(path, size=size)
            except OSError:
                continue
    return ImageFont.load_default()


def generate_storyboard(
    video_path: Path,
    output_path: Path,
    duration_sec: float,
    header_text: str,
    cols: int = 4,
    rows: int = 3,
    tile_w: int = 270,
    tile_h: int = 480,
) -> Path:
    """
    Creates a timestamped 4x3 visual storyboard JPG so Gemini Neon (Antigravity)
    can inspect every take, identify looks, and direct exact cuts without paid API calls.
    """
    output_path.parent.mkdir(parents=True, exist_ok=True)
    total_frames = cols * rows
    if duration_sec <= 0.2:
        timestamps = [0.0]
    else:
        margin = min(0.25, duration_sec * 0.05)
        span = max(0.1, duration_sec - 2 * margin)
        timestamps = [
            round(margin + (span * i / max(total_frames - 1, 1)), 2)
            for i in range(total_frames)
        ]

    header_h = 56
    canvas = Image.new("RGB", (cols * tile_w, header_h + rows * tile_h), (18, 17, 16))
    draw = ImageDraw.Draw(canvas)
    title_font = _load_font(20)
    ts_font = _load_font(18)

    draw.rectangle([0, 0, cols * tile_w, header_h], fill=(28, 25, 23))
    draw.text((16, 16), header_text[:95], fill=(246, 241, 235), font=title_font)

    tmp_dir = output_path.parent / f".tmp_{output_path.stem}"
    tmp_dir.mkdir(parents=True, exist_ok=True)

    try:
        for idx, ts in enumerate(timestamps):
            frame_file = tmp_dir / f"f_{idx:02d}.jpg"
            cmd = [
                "ffmpeg",
                "-y",
                "-ss",
                f"{ts:.2f}",
                "-i",
                str(video_path),
                "-frames:v",
                "1",
                "-vf",
                f"scale={tile_w}:{tile_h}:force_original_aspect_ratio=decrease,"
                f"pad={tile_w}:{tile_h}:(ow-iw)/2:(oh-ih)/2:color=#141211",
                "-q:v",
                "4",
                str(frame_file),
            ]
            subprocess.run(cmd, capture_output=True, text=True)
            if not frame_file.exists():
                continue
            with Image.open(frame_file) as im:
                tile = im.convert("RGB")
            r = idx // cols
            c = idx % cols
            x0 = c * tile_w
            y0 = header_h + r * tile_h
            canvas.paste(tile, (x0, y0))

            # Timestamp pill at top-left of each tile
            label = f"{ts:05.2f}s"
            draw.rectangle([x0 + 8, y0 + 8, x0 + 96, y0 + 36], fill=(20, 18, 17))
            draw.text((x0 + 14, y0 + 12), label, fill=(245, 227, 155), font=ts_font)
            draw.rectangle([x0, y0, x0 + tile_w - 1, y0 + tile_h - 1], outline=(48, 43, 39), width=1)
    finally:
        for f in tmp_dir.glob("*.jpg"):
            f.unlink(missing_ok=True)
        tmp_dir.rmdir()

    canvas.save(output_path, "JPEG", quality=86, optimize=True)
    return output_path


def prepare_asset(
    db: Session,
    asset: RawAsset,
    enable_whisper: bool | None = None,
    force: bool = False,
) -> RawAsset:
    """Runs ffprobe, storyboard generation, silence detection, and faster-whisper for one asset."""
    settings = get_settings()
    if not asset.local_path or not Path(asset.local_path).exists():
        raise FileNotFoundError(f"Arquivo local não encontrado para asset {asset.id}: {asset.local_path}")

    if asset.status == "prepared" and not force:
        return asset

    local = Path(asset.local_path)
    if asset.media_type == "image":
        with Image.open(local) as im:
            asset.width, asset.height = im.size
        asset.duration_sec = 0.0
        asset.storyboard_path = str(local)
        asset.status = "prepared"
        db.commit()
        return asset

    probe = probe_media(local)
    asset.duration_sec = probe.duration_sec
    asset.width = probe.width
    asset.height = probe.height
    asset.fps = probe.fps
    asset.is_hdr = probe.is_hdr
    asset.has_audio = probe.has_audio

    piece = db.get(Piece, asset.piece_id)
    piece_label = piece.name if piece else f"Piece {asset.piece_id}"

    tr = transcribe_video(
        local,
        duration_sec=probe.duration_sec,
        has_audio=probe.has_audio,
        enable_whisper=enable_whisper,
        context_hint=piece.name if piece else None,
    )
    asset.transcript_text = tr.text
    asset.words_json = serialize_words(tr.words)
    asset.silences_json = serialize_silences(tr.silences)
    asset.has_speech = tr.has_speech
    asset.speech_ratio = tr.speech_ratio

    hdr_tag = "HDR" if probe.is_hdr else "SDR"
    mode_tag = "FALADO" if tr.has_speech else "VISUAL"
    header = (
        f"Asset #{asset.id} | {piece_label} | {asset.filename} | "
        f"{probe.duration_sec:.1f}s | {probe.width}x{probe.height} {hdr_tag} | {mode_tag}"
    )
    sb_path = settings.storyboards_dir / f"asset_{asset.id}_{asset.drive_file_id[:8]}.jpg"
    generate_storyboard(local, sb_path, probe.duration_sec, header_text=header)
    asset.storyboard_path = str(sb_path)
    asset.status = "prepared"
    db.commit()
    return asset


def prepare_pieces(
    db: Session,
    piece_ids: list[int] | None = None,
    enable_whisper: bool | None = None,
    force: bool = False,
) -> dict[str, Any]:
    """Prepares all downloaded assets for given pieces (or all pieces) and refreshes manifest.json."""
    query = db.query(RawAsset).filter(RawAsset.local_path.isnot(None))
    if piece_ids:
        query = query.filter(RawAsset.piece_id.in_(piece_ids))
    assets = query.order_by(RawAsset.piece_id.asc(), RawAsset.id.asc()).all()

    prepared_count = 0
    errors: list[str] = []
    for asset in assets:
        try:
            prepare_asset(db, asset, enable_whisper=enable_whisper, force=force)
            prepared_count += 1
        except Exception as exc:  # noqa: BLE001
            logger.exception("Erro ao preparar asset %s", asset.id)
            asset.status = "error"
            db.commit()
            errors.append(f"Asset {asset.id} ({asset.filename}): {exc}")

    # Update piece statuses
    touched_pids = {a.piece_id for a in assets}
    for pid in touched_pids:
        piece = db.get(Piece, pid)
        if piece:
            piece.status = "prepared"
    db.commit()

    manifest_path = write_manifest(db)
    return {
        "prepared_count": prepared_count,
        "errors": errors,
        "manifest_path": str(manifest_path),
    }
