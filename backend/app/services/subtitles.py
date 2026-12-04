from __future__ import annotations

import re
import textwrap
from dataclasses import dataclass
from pathlib import Path
from typing import Any

from app.config import load_playbook_rules
from app.services.fran_graphics import strip_emojis

# Recurring Whisper PT-BR misspellings in Brazilian women's fashion + Fran's official spelling rules
_PTBR_FASHION_WORD_FIXES: dict[str, str] = {
    "petite": "Petit",
    "petit": "Petit",
    "barrel": "Ballon",
    "barril": "Ballon",
    "balon": "Ballon",
    "ballon": "Ballon",
    "tiktok": "TikTok",
    "tiktoc": "TikTok",
    "tiquetoc": "TikTok",
    "tique-toque": "TikTok",
    "tic-toc": "TikTok",
    "vizcose": "viscose",
    "biscose": "viscose",
    "aladinho": "Aladim",
    "aladin": "Aladim",
    "aladim": "Aladim",
    "quimono": "kimono",
    "caímento": "caimento",
    "alfaiatária": "alfaiataria",
    "elastâno": "elastano",
    "poliester": "poliéster",
    "tricot": "tricô",
    "trico": "tricô",
}


def normalize_ptbr_fashion_word(raw_word: str) -> str:
    """Preserves leading/trailing punctuation while fixing common Whisper PT-BR fashion errors."""
    cleaned = strip_emojis(raw_word or "").strip()
    if not cleaned:
        return ""
    m = re.match(r"^([^\wÀ-ÿ]*)(.+?)([^\wÀ-ÿ]*)$", cleaned)
    if not m:
        return cleaned
    prefix, core, suffix = m.groups()
    replacement = _PTBR_FASHION_WORD_FIXES.get(core.lower())
    if replacement:
        # Preserve ALL CAPS if original token was all caps
        if core.isupper() and len(core) > 1:
            replacement = replacement.upper()
        return f"{prefix}{replacement}{suffix}"
    return cleaned


@dataclass
class TimelineMapping:
    asset_id: int
    src_start: float
    src_end: float
    out_start: float
    out_end: float
    speed: float = 1.0


def _ass_time(seconds: float) -> str:
    sec = max(0.0, seconds)
    hours = int(sec // 3600)
    minutes = int((sec % 3600) // 60)
    secs = sec % 60
    centis = int(round((secs - int(secs)) * 100))
    whole = int(secs)
    if centis >= 100:
        whole += 1
        centis = 0
    return f"{hours}:{minutes:02d}:{whole:02d}.{centis:02d}"


def _escape_ass(text: str) -> str:
    cleaned = strip_emojis(text or "").replace("\\", "\\\\").replace("{", "\\{").replace("}", "\\}")
    cleaned = cleaned.replace("\r\n", "\n").replace("\r", "\n")
    return cleaned.replace("\n", "\\N")


def _wrap_text(text: str, max_chars: int) -> str:
    lines = textwrap.wrap(strip_emojis(text).strip(), width=max_chars, break_long_words=False)
    return "\\N".join(_escape_ass(line) for line in lines[:3])


def map_words_to_output_timeline(
    words_by_asset: dict[int, list[dict[str, Any]]],
    timeline: list[TimelineMapping],
) -> list[dict[str, Any]]:
    """
    Projects original word timestamps through jump cuts, silence removal, and speed scaling (e.g. 1.2x)
    onto the final output timeline, applying Fran's PT-BR fashion spelling normalizations.
    """
    mapped: list[dict[str, Any]] = []
    for seg in timeline:
        speed = max(0.25, float(seg.speed or 1.0))
        src_words = words_by_asset.get(seg.asset_id) or []
        for w in src_words:
            ws = float(w["start"])
            we = float(w["end"])
            if we <= seg.src_start or ws >= seg.src_end:
                continue
            clipped_s = max(ws, seg.src_start)
            clipped_e = min(we, seg.src_end)
            if clipped_e - clipped_s < 0.03:
                continue
            token = normalize_ptbr_fashion_word(str(w["word"]))
            if not token:
                continue
            out_s = seg.out_start + (clipped_s - seg.src_start) / speed
            out_e = seg.out_start + (clipped_e - seg.src_start) / speed
            mapped.append(
                {
                    "word": token,
                    "start": round(out_s, 3),
                    "end": round(max(out_e, out_s + 0.06), 3),
                }
            )
    return mapped


def build_ass_subtitles(
    output_path: Path,
    total_duration_sec: float,
    hook_text: str | None = None,
    hook_duration_sec: float = 3.0,
    overlay_phrase: str | None = None,
    cta_text: str | None = None,
    mapped_words: list[dict[str, Any]] | None = None,
    subtitles_enabled: bool = True,
    rules: dict[str, Any] | None = None,
    overlays_rendered_as_png: bool = False,
    lower_body_piece: bool = False,
    cta_start_override: float | None = None,
) -> Path:
    """
    Generates Fran Calheira's clean Estilo D .ASS subtitle file for TikTok Shop 1080x1920:
      - Pure white Montserrat (58px) with soft shadow, NO opaque boxes, NO yellow karaoke
      - Clean 3-word static blocks (Fran's approved rule in analise-conteudos/GUIA_EDICAO.md)
      - Anti-collision: hides subtitles while Hook is visible; lifts to CAP_Y2=960 during the
        Orange Cart Arrow; uses y=1080 on lower-body pieces (pants/skirts/shorts).
      - When overlays_rendered_as_png=True, Hook/Phrase/CartArrow are composited as Pillow RGBA PNGs
        (Great Vibes + Montserrat 800 + Cormorant Italic + animated orange arrow) so .ASS carries only
        clean subtitles without duplicating overlays.
    """
    cfg = rules or load_playbook_rules()
    spec = cfg.get("video_spec") or {}
    safe = cfg.get("safe_zones") or {}
    typo = cfg.get("typography") or {}

    width = int(spec.get("width", 1080))
    height = int(spec.get("height", 1920))
    font = typo.get("font_primary", "Montserrat")

    margin_l = int(safe.get("left_margin_px", 84))
    margin_r = int(safe.get("right_margin_px", 180))
    hook_margin_v = int(safe.get("hook_top_margin_px", 280))
    default_sub_margin_v = int(safe.get("subtitle_bottom_margin_px", 690))
    pants_sub_y = int(safe.get("pants_subtitle_y_px", 1080))
    arrow_sub_y = int(safe.get("arrow_subtitle_y_px", 960))
    cta_margin_v = int(safe.get("cta_bottom_margin_px", 675))

    sub_margin_v = (height - pants_sub_y) if lower_body_piece else default_sub_margin_v

    hook_cfg = typo.get("hook_card") or {}
    phrase_cfg = typo.get("visual_phrase") or {}
    sub_cfg = typo.get("talking_subtitle") or {}
    cta_cfg = typo.get("cta_badge") or {}

    # Note: Montserrat[wght].ttf lists Thin before Regular, so Bold=-1 (weight 600-700) guarantees crisp
    # semi-bold/bold legibility in libass rather than thin hairline strokes!
    header = f"""[Script Info]
ScriptType: v4.00+
PlayResX: {width}
PlayResY: {height}
WrapStyle: 2
ScaledBorderAndShadow: yes

[V4+ Styles]
Format: Name, Fontname, Fontsize, PrimaryColour, SecondaryColour, OutlineColour, BackColour, Bold, Italic, Underline, StrikeOut, ScaleX, ScaleY, Spacing, Angle, BorderStyle, Outline, Shadow, Alignment, MarginL, MarginR, MarginV, Encoding
Style: HookCard,{font},{hook_cfg.get('font_size', 52)},{hook_cfg.get('primary_color', '&H00FFFFFF')},&H00FFFFFF,{hook_cfg.get('outline_color', '&H55000000')},{hook_cfg.get('back_color', '&H99000000')},-1,0,0,0,100,100,0.5,0,{hook_cfg.get('border_style', 1)},{hook_cfg.get('outline', 2)},{hook_cfg.get('shadow', 3)},8,{margin_l},{margin_r},{hook_margin_v},1
Style: VisualPhrase,{font},{phrase_cfg.get('font_size', 64)},{phrase_cfg.get('primary_color', '&H00FFFFFF')},&H00FFFFFF,{phrase_cfg.get('outline_color', '&H55000000')},{phrase_cfg.get('back_color', '&H99000000')},-1,0,0,0,100,100,0.4,0,{phrase_cfg.get('border_style', 1)},{phrase_cfg.get('outline', 2)},{phrase_cfg.get('shadow', 3)},5,{margin_l},{margin_r},0,1
Style: TalkingSub,{font},{sub_cfg.get('font_size', 58)},{sub_cfg.get('primary_color', '&H00FFFFFF')},&H00FFFFFF,{sub_cfg.get('outline_color', '&H99000000')},{sub_cfg.get('back_color', '&H96000000')},-1,0,0,0,100,100,0.3,0,{sub_cfg.get('border_style', 1)},{sub_cfg.get('outline', 0.8)},{sub_cfg.get('shadow', 2.8)},2,90,90,{sub_margin_v},1
Style: CtaBadge,{font},{cta_cfg.get('font_size', 46)},{cta_cfg.get('primary_color', '&H00FFFFFF')},&H00FFFFFF,{cta_cfg.get('outline_color', '&H55000000')},{cta_cfg.get('back_color', '&H99000000')},-1,0,0,0,100,100,0.4,0,{cta_cfg.get('border_style', 1)},{cta_cfg.get('outline', 2)},{cta_cfg.get('shadow', 3)},2,{margin_l},{margin_r},{cta_margin_v},1

[Events]
Format: Layer, Start, End, Style, Name, MarginL, MarginR, MarginV, Effect, Text
"""

    events: list[str] = []

    h_end = min(total_duration_sec, hook_duration_sec) if (hook_text and hook_text.strip() and hook_duration_sec > 0.2) else 0.0
    cta_dur = float(cta_cfg.get("duration_sec", 3.2))
    if cta_start_override is not None:
        cta_start = max(0.0, cta_start_override)
    else:
        cta_start = max(0.0, total_duration_sec - min(cta_dur, total_duration_sec * 0.35))

    # 1. ASS fallback Hook / Visual Phrase / CTA only when PNG overlays are NOT used
    if not overlays_rendered_as_png:
        if h_end > 0.2 and hook_text:
            wrapped = _wrap_text(hook_text.replace("|", " · "), int(hook_cfg.get("max_chars_per_line", 26)))
            events.append(
                f"Dialogue: 2,{_ass_time(0.0)},{_ass_time(h_end)},HookCard,,0,0,0,,{{\\fad(120,180)\\blur2}}{wrapped}"
            )

        if overlay_phrase and overlay_phrase.strip():
            p_start = min(total_duration_sec * 0.35, h_end + 0.15) if h_end > 0 else 0.2
            p_end = max(p_start + 1.2, cta_start - 0.15) if cta_text else total_duration_sec
            p_end = min(p_end, total_duration_sec)
            if p_end > p_start + 0.3:
                wrapped = _wrap_text(overlay_phrase.replace("|", "\n"), int(phrase_cfg.get("max_chars_per_line", 26)))
                events.append(
                    f"Dialogue: 1,{_ass_time(p_start)},{_ass_time(p_end)},VisualPhrase,,0,0,0,,{{\\fad(150,150)\\blur2}}{wrapped}"
                )

    # 2. Fran's Estilo D Clean Static-Block Subtitles (Montserrat white + soft shadow, 3 words/block, zero yellow/boxes)
    if subtitles_enabled and mapped_words:
        max_words = int(sub_cfg.get("max_words_per_chunk", 3))
        max_chars = int(sub_cfg.get("max_chars_per_line", 24))

        chunks: list[list[dict[str, Any]]] = []
        current: list[dict[str, Any]] = []
        current_len = 0
        for w in mapped_words:
            token = strip_emojis(str(w["word"]))
            if not token:
                continue
            gap = (w["start"] - current[-1]["end"]) if current else 0.0
            punct_end = bool(current) and current[-1]["word"][-1:] in ".,!?…"
            if current and (
                len(current) >= max_words
                or current_len + len(token) + 1 > max_chars
                or gap > 0.45
                or punct_end
            ):
                chunks.append(current)
                current = []
                current_len = 0
            current.append({**w, "word": token})
            current_len += len(token) + 1
        if current:
            chunks.append(current)

        for idx, chunk in enumerate(chunks):
            c_start = float(chunk[0]["start"])
            c_end = float(chunk[-1]["end"])
            if idx + 1 < len(chunks):
                next_s = float(chunks[idx + 1][0]["start"])
                if 0.0 < next_s - c_end <= 0.25:
                    c_end = next_s

            # Anti-collision rule (GUIA_EDICAO.md 25/11): never draw subtitles over the Hook!
            if h_end > 0.2 and c_end <= h_end:
                continue
            if h_end > 0.2 and c_start < h_end:
                c_start = h_end + 0.04
            if c_end <= c_start + 0.06:
                continue

            # Anti-collision with Orange Cart Arrow: lift subtitles cleanly to CAP_Y2=960
            if cta_text and cta_text.strip() and c_end > cta_start:
                pos_tag = f"{{\\an2\\pos(540,{arrow_sub_y})\\blur2.5}}"
            else:
                pos_tag = "{\\blur2.5}"

            line_text = pos_tag + " ".join(_escape_ass(item["word"]) for item in chunk)
            events.append(
                f"Dialogue: 1,{_ass_time(c_start)},{_ass_time(c_end)},TalkingSub,,0,0,0,,{line_text}"
            )

    # 3. ASS fallback CTA only when PNG cart arrow is NOT used
    if not overlays_rendered_as_png and cta_text and cta_text.strip() and total_duration_sec >= 2.0:
        wrapped = _wrap_text(cta_text.replace("|", " · "), 28)
        events.append(
            f"Dialogue: 2,{_ass_time(cta_start)},{_ass_time(total_duration_sec)},CtaBadge,,0,0,0,,{{\\fad(180,100)\\blur2}}{wrapped}"
        )

    output_path.parent.mkdir(parents=True, exist_ok=True)
    output_path.write_text(header + "\n".join(events) + "\n", encoding="utf-8")
    return output_path
