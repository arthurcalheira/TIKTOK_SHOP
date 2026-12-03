from __future__ import annotations

import json
import logging
import subprocess
from functools import lru_cache
from pathlib import Path
from typing import Any

from sqlalchemy.orm import Session

from app.config import get_settings, load_playbook_rules
from app.models import Piece, RawAsset, VideoVariation
from app.services.subtitles import TimelineMapping, build_ass_subtitles, map_words_to_output_timeline
from app.services.transcriber import compute_speech_intervals
from app.services.utils import slugify

logger = logging.getLogger(__name__)


@lru_cache(maxsize=1)
def _ffmpeg_has_filter(filter_name: str) -> bool:
    proc = subprocess.run(["ffmpeg", "-hide_banner", "-filters"], capture_output=True, text=True)
    return f" {filter_name} " in (proc.stdout or "")


def _escape_ffmpeg_path(path: Path) -> str:
    raw = str(path.resolve()).replace("\\", "/")
    return raw.replace(":", "\\:").replace("'", "\\'")


def _expand_segments_with_silence_removal(
    raw_segments: list[dict[str, Any]],
    assets_map: dict[int, RawAsset],
    remove_silences: bool,
    pad_sec: float = 0.08,
) -> list[dict[str, Any]]:
    """Splits segments into speech-active sub-segments when remove_silences=True."""
    if not remove_silences:
        return raw_segments

    expanded: list[dict[str, Any]] = []
    for seg in raw_segments:
        asset = assets_map.get(int(seg["asset_id"]))
        if not asset or not asset.silences_json:
            expanded.append(seg)
            continue
        silences = json.loads(asset.silences_json)
        if not silences:
            expanded.append(seg)
            continue

        dur = asset.duration_sec or float(seg["end_sec"])
        active = compute_speech_intervals(dur, silences, pad_sec=pad_sec)
        seg_s = float(seg["start_sec"])
        seg_e = float(seg["end_sec"])
        base_zoom = float(seg.get("zoom", 1.0))

        sub_count = 0
        for act_s, act_e in active:
            cs = max(seg_s, act_s)
            ce = min(seg_e, act_e)
            if ce - cs >= 0.3:
                # Subtle pattern-interrupt alternating micro-zoom across jump cuts
                z = base_zoom if sub_count % 2 == 0 else min(1.08, round(base_zoom + 0.035, 3))
                expanded.append(
                    {
                        "asset_id": asset.id,
                        "start_sec": round(cs, 3),
                        "end_sec": round(ce, 3),
                        "zoom": z,
                    }
                )
                sub_count += 1

        if sub_count == 0:
            expanded.append(seg)

    return expanded


def _build_video_filter_for_segment(
    width: int,
    height: int,
    fps: int,
    is_hdr: bool,
    zoom: float,
) -> str:
    """Normalizes any iPhone vertical/horizontal or HDR clip into crisp 1080x1920 SDR bt709."""
    scale_w = int(round(width * max(1.0, zoom)))
    scale_h = int(round(height * max(1.0, zoom)))
    # Ensure even dimensions for x264
    scale_w += scale_w % 2
    scale_h += scale_h % 2

    chain: list[str] = []
    if is_hdr:
        if _ffmpeg_has_filter("zscale") and _ffmpeg_has_filter("tonemap"):
            chain.append(
                "zscale=t=linear:npl=100,format=gbrpf32le,zscale=p=bt709,"
                "tonemap=tonemap=hable:desat=0,zscale=t=bt709:m=bt709:r=tv"
            )
        elif _ffmpeg_has_filter("colorspace"):
            chain.append("colorspace=all=bt709:iall=bt2020:fast=1")

    chain.append(
        f"scale={scale_w}:{scale_h}:force_original_aspect_ratio=increase,"
        f"crop={width}:{height},"
        f"fps={fps},setsar=1,format=yuv420p"
    )
    return ",".join(chain)


def render_variation(db: Session, variation_id: int) -> VideoVariation:
    """
    Renders a VideoVariation to a TikTok-ready 1080x1920 MP4 using FFmpeg + ASS subtitles,
    saving render_path, ass_path, thumb_path, and rendered_duration_sec.
    """
    settings = get_settings()
    rules = load_playbook_rules()
    spec = rules.get("video_spec") or {}
    width = int(spec.get("width", 1080))
    height = int(spec.get("height", 1920))
    fps = int(spec.get("fps", 30))
    crf = int(spec.get("crf", 20))
    preset = str(spec.get("preset", "medium"))
    audio_bitrate = str(spec.get("audio_bitrate", "192k"))
    audio_sr = int(spec.get("audio_sample_rate", 48000))

    var = db.get(VideoVariation, variation_id)
    if var is None:
        raise ValueError(f"Variação #{variation_id} não encontrada.")

    piece = db.get(Piece, var.piece_id)
    piece_slug = piece.slug if piece else f"piece-{var.piece_id}"

    raw_segments = json.loads(var.segments_json or "[]")
    if not raw_segments:
        raise ValueError(f"Variação #{variation_id} não possui segmentos definidos.")

    asset_ids = {int(s["asset_id"]) for s in raw_segments}
    assets_map: dict[int, RawAsset] = {}
    for aid in asset_ids:
        a = db.get(RawAsset, aid)
        if a is None or not a.local_path or not Path(a.local_path).exists():
            raise FileNotFoundError(f"Asset bruto #{aid} não encontrado localmente para renderização.")
        assets_map[aid] = a

    var.status = "rendering"
    var.error_message = None
    db.commit()

    out_dir = settings.renders_dir / piece_slug
    out_dir.mkdir(parents=True, exist_ok=True)
    base_name = f"{piece_slug}_{slugify(var.variation_code)}_id{var.id}"
    final_mp4 = out_dir / f"{base_name}.mp4"
    ass_file = out_dir / f"{base_name}.ass"
    thumb_file = out_dir / f"{base_name}_thumb.jpg"
    tmp_dir = out_dir / f".tmp_{base_name}"
    tmp_dir.mkdir(parents=True, exist_ok=True)

    try:
        fmt_cfg = (rules.get("formats") or {}).get(var.format_type) or {}
        pad_sec = float(fmt_cfg.get("silence_pad_sec", 0.08))
        segments = _expand_segments_with_silence_removal(
            raw_segments,
            assets_map=assets_map,
            remove_silences=bool(var.remove_silences),
            pad_sec=pad_sec,
        )

        # Resolve effective audio mode
        audio_mode = var.audio_mode
        if audio_mode == "auto":
            has_any_speech = any(assets_map[int(s["asset_id"])].has_speech for s in segments)
            audio_mode = "clean_voice" if has_any_speech else "mute_for_trending"

        # Step 1: Render each normalized segment clip cleanly
        seg_files: list[Path] = []
        timeline: list[TimelineMapping] = []
        out_cursor = 0.0

        for idx, seg in enumerate(segments):
            asset = assets_map[int(seg["asset_id"])]
            src_s = float(seg["start_sec"])
            src_e = float(seg["end_sec"])
            seg_dur = max(0.2, src_e - src_s)
            seg_zoom = max(float(var.zoom_factor or 1.0), float(seg.get("zoom", 1.0)))

            seg_out = tmp_dir / f"seg_{idx:03d}.mp4"
            vf = _build_video_filter_for_segment(
                width=width,
                height=height,
                fps=fps,
                is_hdr=bool(asset.is_hdr),
                zoom=seg_zoom,
            )

            cmd = [
                "ffmpeg",
                "-y",
                "-ss",
                f"{src_s:.3f}",
                "-t",
                f"{seg_dur:.3f}",
                "-i",
                str(asset.local_path),
            ]

            want_real_audio = audio_mode == "clean_voice" and bool(asset.has_audio)
            if want_real_audio:
                af_parts = ["highpass=f=80"]
                if _ffmpeg_has_filter("afftdn"):
                    af_parts.append("afftdn=nf=-25")
                af_parts.append("aresample=async=1")
                cmd += [
                    "-vf",
                    vf,
                    "-af",
                    ",".join(af_parts),
                    "-c:v",
                    "libx264",
                    "-preset",
                    "fast",
                    "-crf",
                    str(max(16, crf - 2)),
                    "-c:a",
                    "aac",
                    "-ar",
                    str(audio_sr),
                    "-ac",
                    "2",
                    "-b:a",
                    audio_bitrate,
                    str(seg_out),
                ]
            else:
                cmd += [
                    "-f",
                    "lavfi",
                    "-t",
                    f"{seg_dur:.3f}",
                    "-i",
                    f"anullsrc=channel_layout=stereo:sample_rate={audio_sr}",
                    "-map",
                    "0:v:0",
                    "-map",
                    "1:a:0",
                    "-vf",
                    vf,
                    "-c:v",
                    "libx264",
                    "-preset",
                    "fast",
                    "-crf",
                    str(max(16, crf - 2)),
                    "-c:a",
                    "aac",
                    "-ar",
                    str(audio_sr),
                    "-ac",
                    "2",
                    "-b:a",
                    audio_bitrate,
                    "-shortest",
                    str(seg_out),
                ]

            proc = subprocess.run(cmd, capture_output=True, text=True)
            if proc.returncode != 0:
                raise RuntimeError(f"FFmpeg falhou no segmento {idx}: {proc.stderr[-600:]}")

            seg_files.append(seg_out)
            timeline.append(
                TimelineMapping(
                    asset_id=asset.id,
                    src_start=src_s,
                    src_end=src_e,
                    out_start=round(out_cursor, 3),
                    out_end=round(out_cursor + seg_dur, 3),
                )
            )
            out_cursor += seg_dur

        total_duration = round(out_cursor, 3)

        # Step 2: Concatenate all segments seamlessly
        concat_mp4 = tmp_dir / "concat.mp4"
        if len(seg_files) == 1:
            concat_mp4 = seg_files[0]
        else:
            concat_list = tmp_dir / "concat.txt"
            concat_list.write_text(
                "\n".join(f"file '{sf.resolve().as_posix()}'" for sf in seg_files) + "\n",
                encoding="utf-8",
            )
            proc = subprocess.run(
                [
                    "ffmpeg",
                    "-y",
                    "-f",
                    "concat",
                    "-safe",
                    "0",
                    "-i",
                    str(concat_list),
                    "-c",
                    "copy",
                    str(concat_mp4),
                ],
                capture_output=True,
                text=True,
            )
            if proc.returncode != 0:
                raise RuntimeError(f"FFmpeg concat falhou: {proc.stderr[-600:]}")

        # Step 3: Build ASS overlay (Hook Card + Visual Phrase + Word-by-Word Subtitles + CTA)
        words_by_asset: dict[int, list[dict[str, Any]]] = {}
        for aid, a in assets_map.items():
            words_by_asset[aid] = json.loads(a.words_json) if a.words_json else []
        mapped_words = map_words_to_output_timeline(words_by_asset, timeline)

        build_ass_subtitles(
            output_path=ass_file,
            total_duration_sec=total_duration,
            hook_text=var.hook_text,
            hook_duration_sec=float(var.hook_duration_sec or 2.8),
            overlay_phrase=var.overlay_phrase,
            cta_text=var.cta_text,
            mapped_words=mapped_words,
            subtitles_enabled=bool(var.subtitles_enabled),
            rules=rules,
        )

        # Step 4: Final mastering pass — burn ASS + loudnorm (if talking) + Rec.709 metadata
        ass_escaped = _escape_ffmpeg_path(ass_file)
        final_vf = f"ass='{ass_escaped}',format=yuv420p"
        final_cmd = [
            "ffmpeg",
            "-y",
            "-i",
            str(concat_mp4),
            "-vf",
            final_vf,
            "-c:v",
            "libx264",
            "-profile:v",
            "high",
            "-level:v",
            "4.2",
            "-preset",
            preset,
            "-crf",
            str(crf),
            "-pix_fmt",
            "yuv420p",
            "-color_primaries",
            "bt709",
            "-color_trc",
            "bt709",
            "-colorspace",
            "bt709",
            "-movflags",
            "+faststart",
        ]

        if audio_mode == "clean_voice":
            target_lufs = float(spec.get("target_lufs", -14.0))
            true_peak = float(spec.get("true_peak_db", -1.5))
            final_cmd += [
                "-af",
                f"loudnorm=I={target_lufs}:TP={true_peak}:LRA=11",
                "-c:a",
                "aac",
                "-ar",
                str(audio_sr),
                "-ac",
                "2",
                "-b:a",
                audio_bitrate,
            ]
        else:
            final_cmd += ["-c:a", "aac", "-ar", str(audio_sr), "-ac", "2", "-b:a", "128k"]

        final_cmd.append(str(final_mp4))
        proc = subprocess.run(final_cmd, capture_output=True, text=True)
        if proc.returncode != 0:
            raise RuntimeError(f"FFmpeg masterização final falhou: {proc.stderr[-800:]}")

        # Step 5: Generate preview thumbnail from ~0.8s (showing Hook Card + dress/outfit!)
        thumb_ts = min(0.8, max(0.0, total_duration * 0.2))
        subprocess.run(
            [
                "ffmpeg",
                "-y",
                "-ss",
                f"{thumb_ts:.2f}",
                "-i",
                str(final_mp4),
                "-frames:v",
                "1",
                "-vf",
                "scale=360:-1",
                "-q:v",
                "4",
                str(thumb_file),
            ],
            capture_output=True,
            text=True,
        )

        var.render_path = str(final_mp4)
        var.ass_path = str(ass_file)
        var.thumb_path = str(thumb_file) if thumb_file.exists() else None
        var.rendered_duration_sec = total_duration
        var.status = "ready"
        var.error_message = None
        db.commit()
        return var
    except Exception as exc:  # noqa: BLE001
        logger.exception("Erro ao renderizar variação %s", variation_id)
        var.status = "error"
        var.error_message = str(exc)[:1000]
        db.commit()
        raise
    finally:
        for f in tmp_dir.glob("*"):
            f.unlink(missing_ok=True)
        if tmp_dir.exists():
            tmp_dir.rmdir()
