from __future__ import annotations

import textwrap
from dataclasses import dataclass
from pathlib import Path
from typing import Any

from app.config import load_playbook_rules


@dataclass
class TimelineMapping:
    asset_id: int
    src_start: float
    src_end: float
    out_start: float
    out_end: float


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
    cleaned = (text or "").replace("\\", "\\\\").replace("{", "\\{").replace("}", "\\}")
    cleaned = cleaned.replace("\r\n", "\n").replace("\r", "\n")
    return cleaned.replace("\n", "\\N")


def _wrap_text(text: str, max_chars: int) -> str:
    lines = textwrap.wrap(text.strip(), width=max_chars, break_long_words=False)
    return "\\N".join(_escape_ass(line) for line in lines[:3])


def map_words_to_output_timeline(
    words_by_asset: dict[int, list[dict[str, Any]]],
    timeline: list[TimelineMapping],
) -> list[dict[str, Any]]:
    """Projects original word timestamps through jump cuts & silence removal onto the final timeline."""
    mapped: list[dict[str, Any]] = []
    for seg in timeline:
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
            out_s = seg.out_start + (clipped_s - seg.src_start)
            out_e = seg.out_start + (clipped_e - seg.src_start)
            mapped.append(
                {
                    "word": str(w["word"]).strip(),
                    "start": round(out_s, 3),
                    "end": round(out_e, 3),
                }
            )
    return mapped


def build_ass_subtitles(
    output_path: Path,
    total_duration_sec: float,
    hook_text: str | None = None,
    hook_duration_sec: float = 2.8,
    overlay_phrase: str | None = None,
    cta_text: str | None = None,
    mapped_words: list[dict[str, Any]] | None = None,
    subtitles_enabled: bool = True,
    rules: dict[str, Any] | None = None,
) -> Path:
    """
    Generates an editorial 'Moda Fashion / Achadinho Chic' .ASS subtitle file strictly respecting
    TikTok Shop 1080x1920 safe zones (keeping clear of top nav, right buttons, and bottom 660px cart).
    """
    cfg = rules or load_playbook_rules()
    spec = cfg.get("video_spec") or {}
    safe = cfg.get("safe_zones") or {}
    typo = cfg.get("typography") or {}

    width = int(spec.get("width", 1080))
    height = int(spec.get("height", 1920))
    font = typo.get("font_primary", "Lato")

    margin_l = int(safe.get("left_margin_px", 120))
    margin_r = int(safe.get("right_margin_px", 240))
    hook_margin_v = int(safe.get("hook_top_margin_px", 340))
    sub_margin_v = int(safe.get("subtitle_bottom_margin_px", 690))
    cta_margin_v = int(safe.get("cta_bottom_margin_px", 675))

    hook_cfg = typo.get("hook_card") or {}
    phrase_cfg = typo.get("visual_phrase") or {}
    sub_cfg = typo.get("talking_subtitle") or {}
    cta_cfg = typo.get("cta_badge") or {}

    header = f"""[Script Info]
ScriptType: v4.00+
PlayResX: {width}
PlayResY: {height}
WrapStyle: 2
ScaledBorderAndShadow: yes

[V4+ Styles]
Format: Name, Fontname, Fontsize, PrimaryColour, SecondaryColour, OutlineColour, BackColour, Bold, Italic, Underline, StrikeOut, ScaleX, ScaleY, Spacing, Angle, BorderStyle, Outline, Shadow, Alignment, MarginL, MarginR, MarginV, Encoding
Style: HookCard,{font},{hook_cfg.get('font_size', 56)},{hook_cfg.get('primary_color', '&H00FFFFFF')},&H00FFFFFF,{hook_cfg.get('outline_color', '&H99141211')},{hook_cfg.get('back_color', '&H99141211')},-1,0,0,0,100,100,0.5,0,{hook_cfg.get('border_style', 3)},{hook_cfg.get('outline', 14)},{hook_cfg.get('shadow', 0)},8,{margin_l},{margin_r},{hook_margin_v},1
Style: VisualPhrase,{font},{phrase_cfg.get('font_size', 52)},{phrase_cfg.get('primary_color', '&H00FFFFFF')},&H00FFFFFF,{phrase_cfg.get('outline_color', '&H80181513')},{phrase_cfg.get('back_color', '&H80181513')},-1,0,0,0,100,100,0.4,0,{phrase_cfg.get('border_style', 3)},{phrase_cfg.get('outline', 13)},{phrase_cfg.get('shadow', 0)},5,{margin_l},{margin_r},0,1
Style: TalkingSub,{font},{sub_cfg.get('font_size', 54)},{sub_cfg.get('primary_color', '&H00FFFFFF')},{sub_cfg.get('highlight_color', '&H009BE3F5')},{sub_cfg.get('outline_color', '&H00141211')},{sub_cfg.get('back_color', '&H66000000')},-1,0,0,0,100,100,0.3,0,{sub_cfg.get('border_style', 1)},{sub_cfg.get('outline', 4)},{sub_cfg.get('shadow', 2)},2,{margin_l},{margin_r},{sub_margin_v},1
Style: CtaBadge,{font},{cta_cfg.get('font_size', 42)},{cta_cfg.get('primary_color', '&H00F2ECE4')},&H00F2ECE4,{cta_cfg.get('outline_color', '&HAA1E1A17')},{cta_cfg.get('back_color', '&HAA1E1A17')},-1,0,0,0,100,100,0.4,0,{cta_cfg.get('border_style', 3)},{cta_cfg.get('outline', 12)},{cta_cfg.get('shadow', 0)},2,{margin_l},{margin_r},{cta_margin_v},1

[Events]
Format: Layer, Start, End, Style, Name, MarginL, MarginR, MarginV, Effect, Text
"""

    events: list[str] = []

    # 1. Hook Card (0.0s -> hook_duration_sec)
    if hook_text and hook_text.strip() and hook_duration_sec > 0.2:
        h_end = min(total_duration_sec, hook_duration_sec)
        wrapped = _wrap_text(hook_text, int(hook_cfg.get("max_chars_per_line", 24)))
        events.append(
            f"Dialogue: 2,{_ass_time(0.0)},{_ass_time(h_end)},HookCard,,0,0,0,,{{\\fad(120,180)}}{wrapped}"
        )

    # 2. Visual Phrase (shown after Hook Card on visual try-on videos)
    cta_dur = float(cta_cfg.get("duration_sec", 3.0))
    cta_start = max(0.0, total_duration_sec - min(cta_dur, total_duration_sec * 0.35))
    if overlay_phrase and overlay_phrase.strip():
        p_start = min(total_duration_sec * 0.35, hook_duration_sec + 0.15) if hook_text else 0.2
        p_end = max(p_start + 1.2, cta_start - 0.15) if cta_text else total_duration_sec
        p_end = min(p_end, total_duration_sec)
        if p_end > p_start + 0.3:
            wrapped = _wrap_text(overlay_phrase, int(phrase_cfg.get("max_chars_per_line", 24)))
            events.append(
                f"Dialogue: 1,{_ass_time(p_start)},{_ass_time(p_end)},VisualPhrase,,0,0,0,,{{\\fad(150,150)}}{wrapped}"
            )

    # 3. Dynamic Word-by-Word Subtitles for Talking Head videos
    if subtitles_enabled and mapped_words:
        max_words = int(sub_cfg.get("max_words_per_chunk", 4))
        max_chars = int(sub_cfg.get("max_chars_per_line", 22))
        highlight = sub_cfg.get("highlight_color", "&H009BE3F5")
        primary = sub_cfg.get("primary_color", "&H00FFFFFF")

        chunks: list[list[dict[str, Any]]] = []
        current: list[dict[str, Any]] = []
        current_len = 0
        for w in mapped_words:
            token = w["word"]
            gap = (w["start"] - current[-1]["end"]) if current else 0.0
            if current and (
                len(current) >= max_words
                or current_len + len(token) + 1 > max_chars
                or gap > 0.45
            ):
                chunks.append(current)
                current = []
                current_len = 0
            current.append(w)
            current_len += len(token) + 1
        if current:
            chunks.append(current)

        for chunk in chunks:
            # Emit one highlighted line per active word in chunk for crisp CapCut-style karaoke
            for active_idx, active_w in enumerate(chunk):
                w_start = float(active_w["start"])
                if active_idx + 1 < len(chunk):
                    w_end = max(float(active_w["end"]), float(chunk[active_idx + 1]["start"]))
                else:
                    w_end = float(active_w["end"])
                if cta_text and w_start >= cta_start:
                    # Lift slightly above CTA badge if overlapping at the end
                    override_pos = "{\\an2\\pos(480,1115)}"
                else:
                    override_pos = ""
                parts: list[str] = []
                for j, item in enumerate(chunk):
                    tok = _escape_ass(item["word"])
                    if j == active_idx:
                        parts.append(f"{{\\c{highlight}&\\fscx106\\fscy106}}{tok}{{\\c{primary}&\\fscx100\\fscy100}}")
                    else:
                        parts.append(tok)
                line_text = override_pos + " ".join(parts)
                events.append(
                    f"Dialogue: 1,{_ass_time(w_start)},{_ass_time(w_end)},TalkingSub,,0,0,0,,{line_text}"
                )

    # 4. Subtle CTA Badge at the end (above bottom 660px TikTok Shop orange cart)
    if cta_text and cta_text.strip() and total_duration_sec >= 2.0:
        wrapped = _wrap_text(cta_text, 28)
        events.append(
            f"Dialogue: 2,{_ass_time(cta_start)},{_ass_time(total_duration_sec)},CtaBadge,,0,0,0,,{{\\fad(180,100)}}{wrapped}"
        )

    output_path.parent.mkdir(parents=True, exist_ok=True)
    output_path.write_text(header + "\n".join(events) + "\n", encoding="utf-8")
    return output_path
