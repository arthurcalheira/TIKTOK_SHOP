from __future__ import annotations

import json
import logging
import subprocess
from functools import lru_cache
from pathlib import Path
from typing import Any

from sqlalchemy.orm import Session

from app.config import get_settings, load_playbook_rules
from app.models import Piece, RawAsset, VideoVariation, utcnow
from app.services.fran_graphics import (
    _normalize_ascii,
    is_lower_body_piece,
    render_fran_cart_arrow_pngs,
    render_fran_highlight_png,
    render_fran_hook_png,
    resolve_fonts_dir,
)
from app.services.subtitles import TimelineMapping, build_ass_subtitles, map_words_to_output_timeline
from app.services.transcriber import compute_speech_intervals
from app.services.utils import slugify

logger = logging.getLogger(__name__)

LIGHT_OUTFIT_KEYWORDS = ("branco", "branca", "off white", "off-white", "creme", "manteiga", "bege", "champanhe")


@lru_cache(maxsize=8)
def _ffmpeg_has_filter(filter_name: str) -> bool:
    proc = subprocess.run(["ffmpeg", "-hide_banner", "-filters"], capture_output=True, text=True)
    return f" {filter_name} " in (proc.stdout or "")


def _escape_ffmpeg_path(path: Path) -> str:
    raw = str(path.resolve()).replace("\\", "/")
    return raw.replace(":", "\\:").replace("'", "\\'")


def _load_asset_words(asset: RawAsset) -> list[dict[str, Any]]:
    if not asset.words_json:
        return []
    try:
        raw = json.loads(asset.words_json)
        if not isinstance(raw, list):
            return []
        return sorted(
            [w for w in raw if isinstance(w, dict) and "start" in w and "end" in w],
            key=lambda w: float(w["start"]),
        )
    except Exception:  # noqa: BLE001
        return []


def _snap_segments_to_speech_boundaries(
    raw_segments: list[dict[str, Any]],
    assets_map: dict[int, RawAsset],
    audio_mode: str,
    max_sentence_extend_sec: float = 2.6,
) -> list[dict[str, Any]]:
    """
    Protects Fran's voice on talking videos by ensuring cuts NEVER slice mid-word
    or cut off mid-sentence at the end of a segment:
      - Start boundary: if start_sec lands inside a spoken word, pulls back to word_start - 0.14s.
      - End boundary: extends past any mid-word cut, and scans forward (up to max_sentence_extend_sec)
        to the next natural sentence end (. ! ? …) or >= 0.35s speech pause + 0.24s breathing tail.
    """
    if audio_mode != "clean_voice":
        return raw_segments

    snapped: list[dict[str, Any]] = []
    for seg in raw_segments:
        asset = assets_map.get(int(seg["asset_id"]))
        if not asset:
            snapped.append(seg)
            continue
        words = _load_asset_words(asset)
        if not words:
            snapped.append(seg)
            continue

        dur = float(asset.duration_sec or seg["end_sec"])
        seg_s = float(seg["start_sec"])
        seg_e = float(seg["end_sec"])

        # 1. Never start mid-word: pull back slightly if seg_s falls inside a word
        for w in words:
            ws, we = float(w["start"]), float(w["end"])
            if ws < seg_s < we:
                seg_s = max(0.0, ws - 0.14)
                break
            if ws >= seg_s:
                # If a word starts right after seg_s with <0.08s lead-in, give a tiny breathing cushion
                if 0.0 <= ws - seg_s < 0.08:
                    seg_s = max(0.0, ws - 0.12)
                break

        # 2. Never cut off mid-word or mid-sentence at the end
        # Find the last word that starts before seg_e
        last_idx = -1
        for i, w in enumerate(words):
            if float(w["start"]) < seg_e:
                last_idx = i
            else:
                break

        if last_idx >= 0:
            chosen_idx = last_idx
            # Check if chosen word is already a clean sentence end or followed by a natural pause
            def _is_clean_end(idx: int) -> bool:
                token = str(words[idx].get("word", "")).strip()
                if token and token[-1] in ".!?…":
                    return True
                if idx + 1 >= len(words):
                    return True
                gap = float(words[idx + 1]["start"]) - float(words[idx]["end"])
                return gap >= 0.35

            if not _is_clean_end(chosen_idx):
                limit_ts = min(dur, seg_e + max_sentence_extend_sec)
                for j in range(chosen_idx + 1, len(words)):
                    if float(words[j]["end"]) > limit_ts:
                        break
                    chosen_idx = j
                    if _is_clean_end(j):
                        break

            # Add natural 0.24s breathing tail (without overlapping the next word if one starts immediately)
            chosen_end = float(words[chosen_idx]["end"])
            if chosen_idx + 1 < len(words):
                next_start = float(words[chosen_idx + 1]["start"])
                tail = min(0.24, max(0.08, (next_start - chosen_end) * 0.65))
            else:
                tail = 0.28
            seg_e = min(dur, max(seg_e, chosen_end + tail))

        snapped.append(
            {
                **seg,
                "start_sec": round(max(0.0, seg_s), 3),
                "end_sec": round(min(dur, max(seg_s + 0.3, seg_e)), 3),
            }
        )
    return snapped


def _expand_segments_with_silence_removal(
    raw_segments: list[dict[str, Any]],
    assets_map: dict[int, RawAsset],
    remove_silences: bool,
    pad_sec: float = 0.18,
    min_pause_sec: float = 0.55,
    allow_zoom: bool = True,
) -> list[dict[str, Any]]:
    """
    Splits segments into speech-active sub-segments when remove_silences=True.
    When word timestamps exist, builds speech phrases directly from words so it is
    mathematically impossible to chop Fran's voice mid-syllable; only dead pauses
    >= min_pause_sec between words are removed, with generous lead-in & breathing tail.
    """
    if not remove_silences:
        return raw_segments

    expanded: list[dict[str, Any]] = []
    for seg in raw_segments:
        asset = assets_map.get(int(seg["asset_id"]))
        if not asset:
            expanded.append(seg)
            continue

        dur = float(asset.duration_sec or seg["end_sec"])
        seg_s = float(seg["start_sec"])
        seg_e = float(seg["end_sec"])
        base_zoom = float(seg.get("zoom", 1.0)) if allow_zoom else 1.0

        words = _load_asset_words(asset)
        active: list[tuple[float, float]] = []

        if words:
            seg_words = [w for w in words if float(w["end"]) > seg_s and float(w["start"]) < seg_e]
            if not seg_words:
                expanded.append(seg)
                continue

            lead_pad = max(0.14, pad_sec)
            tail_pad = max(0.22, pad_sec + 0.04)
            phrase_s = max(seg_s, float(seg_words[0]["start"]) - lead_pad)
            phrase_e = min(seg_e, float(seg_words[0]["end"]) + tail_pad)

            for w in seg_words[1:]:
                ws = float(w["start"])
                we = float(w["end"])
                raw_gap = ws - (phrase_e - tail_pad)
                if raw_gap >= min_pause_sec:
                    active.append((round(phrase_s, 3), round(min(seg_e, phrase_e), 3)))
                    phrase_s = max(seg_s, ws - lead_pad)
                    phrase_e = min(seg_e, we + tail_pad)
                else:
                    phrase_e = max(phrase_e, min(seg_e, we + tail_pad))
            active.append((round(phrase_s, 3), round(min(seg_e, phrase_e), 3)))
        elif asset.silences_json:
            silences = [
                s for s in json.loads(asset.silences_json)
                if float(s.get("duration", 0.0)) >= min_pause_sec
            ]
            if not silences:
                expanded.append(seg)
                continue
            active = compute_speech_intervals(dur, silences, pad_sec=max(0.18, pad_sec))
        else:
            expanded.append(seg)
            continue

        sub_count = 0
        for act_s, act_e in active:
            cs = max(seg_s, act_s)
            ce = min(seg_e, act_e)
            if ce - cs >= 0.35:
                # Subtle pattern-interrupt micro-zoom across jump cuts (disabled on pants/skirts!)
                if allow_zoom:
                    z = base_zoom if sub_count % 2 == 0 else min(1.06, round(base_zoom + 0.03, 3))
                else:
                    z = 1.0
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
    speed: float = 1.0,
    apply_clean_color_grade: bool = True,
) -> str:
    """
    Normalizes any iPhone vertical/horizontal or HDR clip into crisp 1080x1920 SDR bt709
    with Fran's clean color curve (never lifts blacks!) and optional 1.2x speed scaling.
    """
    scale_w = int(round(width * max(1.0, zoom)))
    scale_h = int(round(height * max(1.0, zoom)))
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

    if abs(speed - 1.0) > 0.01:
        chain.append(f"setpts=(PTS-STARTPTS)/{speed:.4f}")

    # Fran's clean crop center leans slightly upper-mid (y*0.38) when zoomed so head stays framed
    if scale_h > height:
        crop_y = int(round((scale_h - height) * 0.38))
        crop_x = int(round((scale_w - width) * 0.5))
        crop_expr = f"crop={width}:{height}:{crop_x}:{crop_y}"
    else:
        crop_expr = f"crop={width}:{height}"

    chain.append(f"scale={scale_w}:{scale_h}:force_original_aspect_ratio=increase,{crop_expr}")

    if apply_clean_color_grade:
        # Fran's approved clean curve from GUIA_EDICAO.md: keeps true blacks (0/0), gently opens midtones,
        # mild vibrancy + crisp 0.15 unsharp compensation.
        chain.append("curves=all='0/0 0.25/0.27 0.5/0.52 0.75/0.76 1/1',eq=saturation=1.05,unsharp=5:5:0.15:3:3:0")

    chain.append(f"fps={fps},setsar=1,format=yuv420p")
    return ",".join(chain)


def _needs_stronger_shadow(piece_name: str, title: str) -> bool:
    hay = _normalize_ascii(f"{piece_name} {title}")
    return any(tok in hay for tok in LIGHT_OUTFIT_KEYWORDS)


def render_variation(db: Session, variation_id: int) -> VideoVariation:
    """
    Renders a VideoVariation to a TikTok Shop-ready 1080x1920 MP4 using Fran Calheira's
    official Estilo D + Gancho Estilo 2 (Great Vibes + Montserrat) + animated Orange Cart Arrow
    adapted from analise-conteudos, composited natively in FFmpeg for fast VPS CPU rendering.
    """
    settings = get_settings()
    rules = load_playbook_rules()
    spec = rules.get("video_spec") or {}
    safe = rules.get("safe_zones") or {}
    typo = rules.get("typography") or {}

    width = int(spec.get("width", 1080))
    height = int(spec.get("height", 1920))
    fps = int(spec.get("fps", 30))
    crf = int(spec.get("crf", 20))
    preset = str(spec.get("preset", "medium"))
    audio_bitrate = str(spec.get("audio_bitrate", "192k"))
    audio_sr = int(spec.get("audio_sample_rate", 48000))
    talking_speed = float(spec.get("talking_speed", 1.2))
    visual_speed = float(spec.get("visual_speed", 1.0))
    freeze_end_sec = float(spec.get("freeze_end_sec", 1.0))
    apply_color_grade = bool(spec.get("apply_clean_color_grade", True))
    use_png_overlays = bool(typo.get("use_fran_png_overlays", True))

    var = db.get(VideoVariation, variation_id)
    if var is None:
        raise ValueError(f"Variação #{variation_id} não encontrada.")

    piece = db.get(Piece, var.piece_id)
    piece_name = piece.name if piece else f"Peça {var.piece_id}"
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
        lower_body = is_lower_body_piece(piece_name, var.title or "")
        shadow_k = float(typo.get("shadow_strength", 1.0))
        if _needs_stronger_shadow(piece_name, var.title or ""):
            shadow_k = max(shadow_k, 1.5)

        # Resolve effective audio mode & speed FIRST so speech-boundary snapping protects clean_voice cuts
        audio_mode = var.audio_mode
        if audio_mode == "auto":
            has_any_speech = any(assets_map[int(s["asset_id"])].has_speech for s in raw_segments)
            audio_mode = "clean_voice" if has_any_speech else "mute_for_trending"
        seg_speed = talking_speed if audio_mode == "clean_voice" else visual_speed
        seg_speed = min(1.35, max(0.8, seg_speed))

        fmt_cfg = (rules.get("formats") or {}).get(var.format_type) or {}
        pad_sec = float(fmt_cfg.get("silence_pad_sec", 0.18))
        min_pause_sec = float(fmt_cfg.get("min_silence_duration_sec", 0.55))

        snapped_segments = _snap_segments_to_speech_boundaries(
            raw_segments,
            assets_map=assets_map,
            audio_mode=audio_mode,
        )
        segments = _expand_segments_with_silence_removal(
            snapped_segments,
            assets_map=assets_map,
            remove_silences=bool(var.remove_silences),
            pad_sec=pad_sec,
            min_pause_sec=min_pause_sec,
            allow_zoom=not lower_body,
        )

        # Step 1: Render each normalized segment clip cleanly
        seg_files: list[Path] = []
        timeline: list[TimelineMapping] = []
        out_cursor = 0.0

        for idx, seg in enumerate(segments):
            asset = assets_map[int(seg["asset_id"])]
            src_s = float(seg["start_sec"])
            src_e = float(seg["end_sec"])
            raw_dur = max(0.2, src_e - src_s)
            out_dur = raw_dur / seg_speed
            seg_zoom = 1.0 if lower_body else max(float(var.zoom_factor or 1.0), float(seg.get("zoom", 1.0)))

            seg_out = tmp_dir / f"seg_{idx:03d}.mp4"
            vf = _build_video_filter_for_segment(
                width=width,
                height=height,
                fps=fps,
                is_hdr=bool(asset.is_hdr),
                zoom=seg_zoom,
                speed=seg_speed,
                apply_clean_color_grade=apply_color_grade,
            )

            cmd = [
                "ffmpeg",
                "-y",
                "-ss",
                f"{src_s:.3f}",
                "-t",
                f"{raw_dur:.3f}",
                "-i",
                str(asset.local_path),
            ]

            want_real_audio = audio_mode == "clean_voice" and bool(asset.has_audio)
            if want_real_audio:
                af_parts = ["highpass=f=80"]
                if _ffmpeg_has_filter("afftdn"):
                    af_parts.append("afftdn=nf=-25")
                if abs(seg_speed - 1.0) > 0.01:
                    af_parts.append(f"atempo={seg_speed:.4f}")
                af_parts.append("aresample=async=1")
                # Smooth micro-fades eliminate clicks on jump cuts and prevent abrupt ending chops
                if out_dur > 0.25:
                    fade_in_d = 0.025
                    fade_out_d = 0.09 if idx == len(segments) - 1 else 0.035
                    fade_out_st = max(fade_in_d + 0.05, out_dur - fade_out_d)
                    af_parts.append(f"afade=t=in:st=0:d={fade_in_d:.3f}")
                    af_parts.append(f"afade=t=out:st={fade_out_st:.3f}:d={fade_out_d:.3f}")
                cmd += [
                    "-vf",
                    vf,
                    "-af",
                    ",".join(af_parts),
                    "-c:v",
                    "libx264",
                    "-preset",
                    "ultrafast",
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
                    f"{out_dur:.3f}",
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
                    "ultrafast",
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

            proc = subprocess.run(cmd, capture_output=True, text=True, timeout=180)
            if proc.returncode != 0:
                raise RuntimeError(f"FFmpeg falhou no segmento {idx}: {proc.stderr[-600:]}")

            seg_files.append(seg_out)
            timeline.append(
                TimelineMapping(
                    asset_id=asset.id,
                    src_start=src_s,
                    src_end=src_e,
                    out_start=round(out_cursor, 3),
                    out_end=round(out_cursor + out_dur, 3),
                    speed=seg_speed,
                )
            )
            out_cursor += out_dur

        base_duration = round(out_cursor, 3)
        has_cta = bool(var.cta_text and var.cta_text.strip() and base_duration >= 2.0)
        eff_freeze = freeze_end_sec if (has_cta and freeze_end_sec > 0.05) else 0.0
        final_duration = round(base_duration + eff_freeze, 3)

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

        # Step 3: Compute clean non-overlapping windows for Hook, Mid Highlight, and Orange Cart Arrow
        hook_dur = float(var.hook_duration_sec or (typo.get("hook_card") or {}).get("default_duration_sec", 3.0))
        h_end = min(base_duration, hook_dur) if (var.hook_text and var.hook_text.strip() and hook_dur > 0.2) else 0.0

        cta_cfg = typo.get("cta_badge") or {}
        cta_dur = float(cta_cfg.get("duration_sec", 3.2))
        cta_start = max(h_end + 0.1, final_duration - min(cta_dur, final_duration * 0.42)) if has_cta else final_duration

        p_start = 0.0
        p_end = 0.0
        if var.overlay_phrase and var.overlay_phrase.strip():
            p_start = min(base_duration * 0.38, h_end + 0.15) if h_end > 0 else 0.2
            p_end = max(p_start + 1.2, cta_start - 0.15) if has_cta else base_duration
            p_end = min(p_end, base_duration)

        # Step 4: Build clean Estilo D .ASS subtitles (Montserrat white, zero yellow/boxes, anti-collision)
        words_by_asset: dict[int, list[dict[str, Any]]] = {}
        for aid, a in assets_map.items():
            words_by_asset[aid] = json.loads(a.words_json) if a.words_json else []
        mapped_words = map_words_to_output_timeline(words_by_asset, timeline)

        build_ass_subtitles(
            output_path=ass_file,
            total_duration_sec=final_duration,
            hook_text=var.hook_text,
            hook_duration_sec=h_end,
            overlay_phrase=var.overlay_phrase,
            cta_text=var.cta_text,
            mapped_words=mapped_words,
            subtitles_enabled=bool(var.subtitles_enabled),
            rules=rules,
            overlays_rendered_as_png=use_png_overlays,
            lower_body_piece=lower_body,
            cta_start_override=cta_start if has_cta else None,
        )

        # Step 5: Generate Fran's Pillow RGBA PNG overlays (Hook Estilo 2 + Destaque Estilo D + Seta Carrinho Laranja)
        extra_inputs: list[str] = []
        filter_steps: list[str] = []
        cur_v = "0:v"
        next_in = 1

        # Apply final freeze frame (1.0s) before compositing so the animated orange arrow keeps bouncing!
        if eff_freeze > 0.0:
            filter_steps.append(f"[{cur_v}]tpad=stop_mode=clone:stop_duration={eff_freeze:.3f}[vpad]")
            cur_v = "vpad"

        # Burn Estilo D ASS subtitles with bundled Montserrat font dir
        ass_escaped = _escape_ffmpeg_path(ass_file)
        fonts_dir = resolve_fonts_dir()
        if fonts_dir.is_dir():
            fonts_escaped = _escape_ffmpeg_path(fonts_dir)
            filter_steps.append(f"[{cur_v}]ass='{ass_escaped}':fontsdir='{fonts_escaped}'[vsub]")
        else:
            filter_steps.append(f"[{cur_v}]ass='{ass_escaped}'[vsub]")
        cur_v = "vsub"

        if use_png_overlays:
            top_safe = int(safe.get("top_blocked_px", 270))
            hook_top_y = max(top_safe, int(safe.get("hook_top_margin_px", 280)))
            phrase_center_y = int(safe.get("pants_phrase_y_px", 880)) if lower_body else int(safe.get("visual_phrase_y_px", 1120))

            # 5a. Hook PNG (Great Vibes + Montserrat 800 + soft shadow) — decoded ONCE in RAM
            if h_end > 0.2 and var.hook_text:
                hook_png = tmp_dir / "hook.png"
                is_center_hook = (getattr(var, "hook_position", None) or "top").lower() == "center"
                _, _, hh = render_fran_hook_png(
                    hook_text=var.hook_text,
                    output_path=hook_png,
                    piece_name=piece_name,
                    shadow_strength=shadow_k,
                    compact_top=not is_center_hook,
                )
                hook_y = max(top_safe, int(920 - hh / 2)) if is_center_hook else hook_top_y
                hook_frames = max(1, int(round(min(final_duration, h_end + 0.15) * fps)))
                extra_inputs += ["-i", str(hook_png)]
                fade_out_st = max(0.0, h_end - 0.22)
                filter_steps.append(
                    f"[{next_in}:v]format=rgba,loop=loop={hook_frames}:size=1:start=0,"
                    f"setpts=N/{fps}/TB,fade=t=out:st={fade_out_st:.3f}:d=0.22:alpha=1[hk];"
                    f"[{cur_v}][hk]overlay=x=0:y={hook_y}:enable='between(t,0,{h_end:.3f})':eof_action=pass[vhk]"
                )
                cur_v = "vhk"
                next_in += 1

            # 5b. Mid Highlight / Visual Phrase PNG (Estilo D: Montserrat 800 + Cormorant Italic)
            if var.overlay_phrase and var.overlay_phrase.strip() and p_end > p_start + 0.3:
                phrase_png = tmp_dir / "phrase.png"
                _, _, ph = render_fran_highlight_png(
                    phrase_text=var.overlay_phrase,
                    output_path=phrase_png,
                    size=70,
                    shadow_strength=shadow_k,
                )
                py = max(top_safe, int(phrase_center_y - ph / 2))
                phrase_frames = max(1, int(round(min(final_duration, p_end + 0.15) * fps)))
                extra_inputs += ["-i", str(phrase_png)]
                p_fade_out = max(p_start, p_end - 0.22)
                filter_steps.append(
                    f"[{next_in}:v]format=rgba,loop=loop={phrase_frames}:size=1:start=0,"
                    f"setpts=N/{fps}/TB,fade=t=in:st={p_start:.3f}:d=0.22:alpha=1,"
                    f"fade=t=out:st={p_fade_out:.3f}:d=0.22:alpha=1[ph];"
                    f"[{cur_v}][ph]overlay=x=0:y={py}:enable='between(t,{p_start:.3f},{p_end:.3f})':eof_action=pass[vph]"
                )
                cur_v = "vph"
                next_in += 1

            # 5c. Animated TikTok Shop Orange Cart Arrow CTA (seta_carrinho.py adapted to native FFmpeg!)
            if has_cta and var.cta_text:
                seta_txt_png = tmp_dir / "seta_txt.png"
                seta_arrow_png = tmp_dir / "seta_arrow.png"
                seta_info = render_fran_cart_arrow_pngs(
                    cta_text=var.cta_text,
                    txt_output_path=seta_txt_png,
                    arrow_output_path=seta_arrow_png,
                    ponta_y=int(safe.get("seta_ponta_y", 1478)),
                    seta_x=int(safe.get("seta_x", 175)),
                    margin_x=int(safe.get("left_margin_px", 84)),
                    shadow_strength=shadow_k,
                )
                cta_frames = max(1, int(round((final_duration + 0.15) * fps)))
                # Static CTA text block ("clica aqui no / CARRINHO LARANJA" + cart icon) — decoded ONCE
                extra_inputs += ["-i", str(seta_txt_png)]
                filter_steps.append(
                    f"[{next_in}:v]format=rgba,loop=loop={cta_frames}:size=1:start=0,"
                    f"setpts=N/{fps}/TB,fade=t=in:st={cta_start:.3f}:d=0.25:alpha=1[stxt];"
                    f"[{cur_v}][stxt]overlay=x={seta_info['txt_x']}:y={seta_info['txt_y']}:"
                    f"enable='between(t,{cta_start:.3f},{final_duration:.3f})':eof_action=pass[vstxt]"
                )
                cur_v = "vstxt"
                next_in += 1

                # Bouncing orange arrow pointing straight down to TikTok Shop's bottom-left orange cart — decoded ONCE
                extra_inputs += ["-i", str(seta_arrow_png)]
                ay = int(seta_info["arrow_y"])
                ax = int(seta_info["arrow_x"])
                # Smooth entry drop (-40px -> 0 over 0.35s) + gentle 0.9s downward bounce (+16px)
                y_expr = (
                    f"{ay}+round(-40*max(0,1-(t-{cta_start:.3f})/0.35)"
                    f"+16*(0.5-0.5*cos(max(0,t-{cta_start:.3f})*2*PI/0.9)))"
                )
                filter_steps.append(
                    f"[{next_in}:v]format=rgba,loop=loop={cta_frames}:size=1:start=0,"
                    f"setpts=N/{fps}/TB,fade=t=in:st={cta_start:.3f}:d=0.25:alpha=1[sarr];"
                    f"[{cur_v}][sarr]overlay=x={ax}:y='{y_expr}':"
                    f"enable='between(t,{cta_start:.3f},{final_duration:.3f})':eof_action=pass[vsarr]"
                )
                cur_v = "vsarr"
                next_in += 1

        filter_steps.append(f"[{cur_v}]format=yuv420p[vout]")
        filter_complex = ";".join(filter_steps)

        # Step 6: Final mastering pass — H.264 High 4.1, 30fps, BT.709, loudnorm -14 LUFS, +faststart
        final_cmd = [
            "ffmpeg",
            "-y",
            "-i",
            str(concat_mp4),
            *extra_inputs,
            "-filter_complex",
            filter_complex,
            "-map",
            "[vout]",
            "-map",
            "0:a:0",
            "-t",
            f"{final_duration:.3f}",
            "-c:v",
            "libx264",
            "-profile:v",
            "high",
            "-level:v",
            "4.1",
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
            af_final = f"loudnorm=I={target_lufs}:TP={true_peak}:LRA=11"
            if eff_freeze > 0.0:
                af_final += ",apad"
            final_cmd += [
                "-af",
                af_final,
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
            if eff_freeze > 0.0:
                final_cmd += ["-af", "apad"]
            final_cmd += ["-c:a", "aac", "-ar", str(audio_sr), "-ac", "2", "-b:a", "128k"]

        final_cmd.append(str(final_mp4))
        proc = subprocess.run(final_cmd, capture_output=True, text=True, timeout=240)
        if proc.returncode != 0:
            raise RuntimeError(f"FFmpeg masterização final falhou: {proc.stderr[-900:]}")

        # Step 7: Generate preview thumbnail from ~0.8s (showing Hook Estilo 2 + outfit!)
        thumb_ts = min(0.8, max(0.0, final_duration * 0.2))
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

        # Step 7b: Generate lightweight 480p web preview MP4 (~10x smaller for instant smooth browser playback)
        try:
            ensure_web_preview_mp4(final_mp4)
        except Exception as prev_exc:  # noqa: BLE001
            logger.warning("Preview web opcional falhou (mantendo master 1080p): %s", prev_exc)

        var.render_path = str(final_mp4)
        var.ass_path = str(ass_file)
        var.thumb_path = str(thumb_file) if thumb_file.exists() else None
        var.rendered_duration_sec = final_duration
        var.status = "ready"
        var.error_message = None
        var.updated_at = utcnow()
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


_PREVIEW_LOCKS: dict[str, Any] = {}
_PREVIEW_LOCKS_GUARD = None


def _get_preview_lock(key: str):
    import threading

    global _PREVIEW_LOCKS_GUARD
    if _PREVIEW_LOCKS_GUARD is None:
        _PREVIEW_LOCKS_GUARD = threading.Lock()
    with _PREVIEW_LOCKS_GUARD:
        lock = _PREVIEW_LOCKS.get(key)
        if lock is None:
            lock = threading.Lock()
            _PREVIEW_LOCKS[key] = lock
        return lock


def ensure_web_preview_mp4(master_path: Path) -> Path:
    """
    Returns a lightweight 480x854 (~900 kbps, 1s keyframes, +faststart) cached MP4
    for silky-smooth browser playback over VPS HTTP without ever touching the full
    1080x1920 CRF 20 Master MP4 used for TikTok Shop uploads and downloads.
    """
    if not master_path.exists():
        return master_path

    preview_path = master_path.with_suffix(".preview.mp4")
    master_mtime = master_path.stat().st_mtime
    if (
        preview_path.exists()
        and preview_path.stat().st_mtime >= master_mtime
        and preview_path.stat().st_size > 10_000
    ):
        return preview_path

    lock = _get_preview_lock(str(master_path.resolve()))
    with lock:
        if (
            preview_path.exists()
            and preview_path.stat().st_mtime >= master_mtime
            and preview_path.stat().st_size > 10_000
        ):
            return preview_path

        tmp_preview = master_path.with_suffix(".preview.tmp.mp4")
        cmd = [
            "ffmpeg",
            "-y",
            "-i",
            str(master_path),
            "-vf",
            "scale=480:-2:flags=fast_bilinear",
            "-c:v",
            "libx264",
            "-preset",
            "ultrafast",
            "-crf",
            "28",
            "-maxrate",
            "1200k",
            "-bufsize",
            "2400k",
            "-pix_fmt",
            "yuv420p",
            "-g",
            "30",
            "-keyint_min",
            "30",
            "-c:a",
            "aac",
            "-b:a",
            "96k",
            "-ac",
            "2",
            "-movflags",
            "+faststart",
            str(tmp_preview),
        ]
        proc = subprocess.run(cmd, capture_output=True, text=True, timeout=90)
        if proc.returncode == 0 and tmp_preview.exists() and tmp_preview.stat().st_size > 5_000:
            tmp_preview.replace(preview_path)
            return preview_path
        tmp_preview.unlink(missing_ok=True)
        logger.warning("Fallback para master MP4 (preview 480p falhou): %s", proc.stderr[-300:])
        return master_path
