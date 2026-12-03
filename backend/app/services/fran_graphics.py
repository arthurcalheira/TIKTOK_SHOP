from __future__ import annotations

import os
import re
import unicodedata
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont

VIDEO_W = 1080
VIDEO_H = 1920
ORANGE_CART_RGB = (255, 122, 26)  # Exact TikTok Shop orange cart tone from Fran's seta_carrinho.py
EMOJI_RE = re.compile(r"[\U00010000-\U0010FFFF\u2600-\u27BF\uFE0F]")

LOWER_BODY_KEYWORDS = (
    "calca",
    "wide leg",
    "pantalona",
    "barrel",
    "ballon",
    "baggy",
    "jeans",
    "short",
    "bermuda",
    "saia",
    "pantacourt",
    "legging",
)


def strip_emojis(text: str) -> str:
    return re.sub(r"\s{2,}", " ", EMOJI_RE.sub("", text or "")).strip()


def _normalize_ascii(text: str) -> str:
    nfkd = unicodedata.normalize("NFKD", (text or "").lower())
    return "".join(c for c in nfkd if not unicodedata.combining(c))


def is_lower_body_piece(piece_name: str = "", title: str = "") -> bool:
    """
    Implements Fran's rule (17/11 & 29/11): pants/skirts/shorts videos must keep texts high
    (chest height y=880, captions y=1080) and disable zoom so the full leg silhouette stays visible.
    """
    hay = _normalize_ascii(f"{piece_name} {title}")
    return any(kw in hay for kw in LOWER_BODY_KEYWORDS)


def resolve_fonts_dir() -> Path:
    """Returns the bundled assets/fonts directory containing Fran's OFL fonts."""
    env_dir = os.environ.get("FRAN_FONTS_DIR")
    if env_dir and Path(env_dir).is_dir():
        return Path(env_dir)
    # backend/app/services/fran_graphics.py -> repo root -> assets/fonts
    repo_root = Path(__file__).resolve().parents[3]
    bundled = repo_root / "assets" / "fonts"
    if bundled.is_dir():
        return bundled
    return Path.cwd() / "assets" / "fonts"


def _load_font(filename: str, size: int, weight: int | None = None) -> ImageFont.FreeTypeFont:
    fonts_dir = resolve_fonts_dir()
    candidate = fonts_dir / filename
    if candidate.exists():
        font = ImageFont.truetype(str(candidate), size)
        if weight is not None:
            try:
                font.set_variation_by_axes([weight])
            except Exception:  # noqa: BLE001
                pass
        return font

    # Graceful fallback if bundled fonts are missing in an exotic environment
    for fallback in (
        "/usr/share/fonts/truetype/lato/Lato-Bold.ttf",
        "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf",
        "/usr/share/fonts/truetype/liberation/LiberationSans-Bold.ttf",
    ):
        if Path(fallback).exists():
            return ImageFont.truetype(fallback, size)
    return ImageFont.load_default()


def font_sans(size: int, weight: int = 500) -> ImageFont.FreeTypeFont:
    return _load_font("Montserrat[wght].ttf", size, weight=weight)


def font_serif_italic(size: int, weight: int = 700) -> ImageFont.FreeTypeFont:
    return _load_font("CormorantGaramond-Italic[wght].ttf", size, weight=weight)


def font_script(size: int) -> ImageFont.FreeTypeFont:
    return _load_font("GreatVibes-Regular.ttf", size, weight=None)


def apply_fran_shadow(img: Image.Image, shadow_strength: float = 1.0) -> Image.Image:
    """
    Fran's exact Estilo D dual-layer soft shadow (crisp close shadow + wide subtle glow),
    no opaque boxes and no heavy black outline. Use shadow_strength=1.6 on white outfits.
    """
    arr = np.array(img, dtype=np.uint8)
    alpha_ch = arr[..., 3]
    sh = np.array(Image.fromarray(alpha_ch).filter(ImageFilter.GaussianBlur(6)), dtype=np.float32) * 0.9
    gl = np.array(Image.fromarray(alpha_ch).filter(ImageFilter.GaussianBlur(26)), dtype=np.float32) * 1.6
    k = max(0.5, float(shadow_strength))
    base = np.clip(np.maximum(np.roll(sh, 3, axis=0) * k, gl * k), 0, min(235.0, 150.0 * k))

    rgba = arr.astype(np.float32)
    ta = rgba[..., 3] / 255.0
    out_alpha = rgba[..., 3] + base * (1.0 - ta)
    out = np.zeros_like(rgba)
    out[..., :3] = np.where(
        out_alpha[..., None] > 0,
        rgba[..., :3] * ta[..., None] * 255.0 / np.maximum(out_alpha[..., None], 1.0),
        0.0,
    )
    out[..., 3] = out_alpha
    return Image.fromarray(out.clip(0, 255).astype(np.uint8), "RGBA")


def _text_width(draw: ImageDraw.ImageDraw, text: str, font: ImageFont.FreeTypeFont, tracking: int = 0) -> float:
    if not text:
        return 0.0
    if tracking:
        return sum(draw.textlength(ch, font=font) for ch in text) + tracking * (len(text) - 1)
    return float(draw.textlength(text, font=font))


def _fit_font(
    text: str,
    maker,
    size: int,
    tracking: int = 0,
    max_width: int = 920,
    min_size: int = 28,
) -> tuple[ImageFont.FreeTypeFont, int]:
    tmp = ImageDraw.Draw(Image.new("RGBA", (1, 1)))
    cur = size
    while cur > min_size:
        f = maker(cur)
        if _text_width(tmp, text, f, tracking) <= max_width:
            return f, cur
        cur -= 3
    return maker(cur), cur


def _draw_tracked_line(
    draw: ImageDraw.ImageDraw,
    text: str,
    font: ImageFont.FreeTypeFont,
    y: float,
    tracking: int = 0,
    width: int = VIDEO_W,
    align: str = "center",
    margin_x: int = 84,
    fill: tuple[int, int, int, int] = (255, 255, 255, 255),
) -> None:
    if not text:
        return
    if tracking:
        w = _text_width(draw, text, font, tracking)
        x = (width - w) / 2.0 if align == "center" else float(margin_x)
        for ch in text:
            draw.text((x, y), ch, font=font, fill=fill)
            x += draw.textlength(ch, font=font) + tracking
    else:
        bbox = draw.textbbox((0, 0), text, font=font)
        tw = bbox[2] - bbox[0]
        x = (width - tw) / 2.0 - bbox[0] if align == "center" else float(margin_x) - bbox[0]
        draw.text((x, y), text, font=font, fill=fill)


def _split_hook_parts(hook_text: str, piece_name: str | None = None) -> tuple[str, str, str]:
    """
    Parses Fran's Estilo 2 hook syntax:
      - Structured: 'frase cursiva | DESTAQUE | apoio opcional' (e.g. 'achadinho do dia | CALÇA ALADIM | tecido fluido')
      - Plain sentence: gracefully splits into cursive lead-in + uppercase Montserrat punchline.
    """
    clean = strip_emojis(hook_text)
    if "|" in clean:
        parts = [p.strip() for p in clean.split("|") if p.strip()]
        if len(parts) >= 3:
            return parts[0], parts[1].upper(), parts[2].upper()
        if len(parts) == 2:
            return parts[0], parts[1].upper(), ""
        if len(parts) == 1:
            clean = parts[0]

    words = clean.split()
    if len(words) <= 3:
        cursive = "achadinho do dia"
        headline = clean.upper()
        support = (piece_name or "").upper() if piece_name and _normalize_ascii(piece_name) not in _normalize_ascii(clean) else ""
        return cursive, headline, support

    # Split natural Portuguese hook into an airy cursive top line (~3-4 words) + bold uppercase punchline
    split_idx = min(max(2, len(words) // 2), 4)
    cursive = " ".join(words[:split_idx]).lower()
    headline = " ".join(words[split_idx:]).upper()
    support = ""
    if piece_name and _normalize_ascii(piece_name) not in _normalize_ascii(clean):
        support = piece_name.strip().upper()
    return cursive, headline, support


def render_fran_hook_png(
    hook_text: str,
    output_path: Path,
    piece_name: str | None = None,
    shadow_strength: float = 1.0,
    compact_top: bool = True,
) -> tuple[Path, int, int]:
    """
    Renders Fran's approved Hook Estilo 2 (gancho_script.py):
      - Cursive lead-in in Great Vibes
      - Bold uppercase headline in Montserrat 800 with wide letter spacing
      - Optional small uppercase support line in Montserrat 600
      - Pure white with Fran's soft shadow, zero opaque box!
    Returns (path, width, height).
    """
    cursive, headline, support = _split_hook_parts(hook_text, piece_name=piece_name)

    cur_size = 132 if compact_top else 160
    head_size = 96 if compact_top else 116
    sup_size = 34
    max_w = 900

    lines: list[tuple[str, ImageFont.FreeTypeFont, int, int]] = []
    for sub in [s.strip() for s in cursive.split("\n") if s.strip()]:
        f_cur, s_cur = _fit_font(sub, font_script, cur_size, tracking=0, max_width=max_w, min_size=56)
        lines.append((sub, f_cur, int(s_cur * 1.04), 0))

    if headline:
        # Wrap long headline into max 2 clean uppercase lines
        if len(headline) > 22 and " " in headline:
            mid = len(headline) // 2
            sp_idx = headline.rfind(" ", 0, mid + 5)
            if sp_idx <= 0:
                sp_idx = headline.find(" ", mid)
            head_lines = [headline[:sp_idx].strip(), headline[sp_idx:].strip()] if sp_idx > 0 else [headline]
        else:
            head_lines = [headline]
        for hl in head_lines:
            f_h, s_h = _fit_font(hl, lambda z: font_sans(z, 800), head_size, tracking=10, max_width=max_w, min_size=42)
            lines.append((hl, f_h, int(s_h * 1.24), 10))

    if support:
        f_sup, s_sup = _fit_font(support, lambda z: font_sans(z, 600), sup_size, tracking=3, max_width=max_w, min_size=24)
        lines.append((support, f_sup, int(s_sup * 1.35), 3))

    total_h = sum(item[2] for item in lines) + 84
    img = Image.new("RGBA", (VIDEO_W, total_h), (0, 0, 0, 0))
    draw = ImageDraw.Draw(img)
    y = 38.0
    for txt, fnt, lh, tr in lines:
        _draw_tracked_line(draw, txt, fnt, y, tracking=tr, width=VIDEO_W, align="center")
        y += lh

    final_img = apply_fran_shadow(img, shadow_strength=shadow_strength)
    output_path.parent.mkdir(parents=True, exist_ok=True)
    final_img.save(output_path)
    return output_path, VIDEO_W, final_img.height


def render_fran_highlight_png(
    phrase_text: str,
    output_path: Path,
    size: int = 70,
    shadow_strength: float = 1.0,
) -> tuple[Path, int, int]:
    """
    Renders Fran's Estilo D mid-video highlight (estilo_d.texto):
      - Line 1: UPPERCASE Montserrat 800 (size ~70, tracking 4)
      - Line 2 (optional): Cormorant Garamond Italic 700 (size * 0.85)
      - Pure white + soft shadow, zero opaque box!
    """
    clean = strip_emojis(phrase_text)
    if "|" in clean:
        raw_lines = [p.strip() for p in clean.split("|") if p.strip()]
    elif "\n" in clean:
        raw_lines = [p.strip() for p in clean.split("\n") if p.strip()]
    elif ":" in clean and len(clean) > 20:
        a, b = clean.split(":", 1)
        raw_lines = [a.strip(), b.strip()]
    elif len(clean) > 26 and " " in clean:
        mid = len(clean) // 2
        idx = clean.rfind(" ", 0, mid + 6)
        if idx <= 0:
            idx = clean.find(" ", mid)
        raw_lines = [clean[:idx].strip(), clean[idx:].strip()] if idx > 0 else [clean]
    else:
        raw_lines = [clean]

    lines: list[tuple[str, ImageFont.FreeTypeFont, int, int]] = []
    t0 = raw_lines[0].upper()
    tr0 = 4 if size >= 65 else 3
    f0, s0 = _fit_font(t0, lambda z: font_sans(z, 800), int(size * 0.95), tracking=tr0, max_width=900, min_size=34)
    lines.append((t0, f0, int(s0 * 1.2), tr0))

    for extra in raw_lines[1:3]:
        fe, se = _fit_font(extra, lambda z: font_serif_italic(z, 700), int(size * 0.88), tracking=0, max_width=900, min_size=34)
        lines.append((extra, fe, int(se * 1.15), 0))

    total_h = sum(item[2] for item in lines) + 80
    img = Image.new("RGBA", (VIDEO_W, total_h), (0, 0, 0, 0))
    draw = ImageDraw.Draw(img)
    y = 38.0
    for txt, fnt, lh, tr in lines:
        _draw_tracked_line(draw, txt, fnt, y, tracking=tr, width=VIDEO_W, align="center")
        y += lh

    final_img = apply_fran_shadow(img, shadow_strength=shadow_strength)
    output_path.parent.mkdir(parents=True, exist_ok=True)
    final_img.save(output_path)
    return output_path, VIDEO_W, final_img.height


def _draw_cart_icon(draw: ImageDraw.ImageDraw, x: int, y: int, s: int, color: tuple[int, int, int, int]) -> None:
    """Draws Fran's crisp minimalist shopping cart icon next to CARRINHO LARANJA."""
    lw = max(4, s // 9)
    draw.line(
        [
            (x, y),
            (x + s * 0.18, y),
            (x + s * 0.32, y + s * 0.55),
            (x + s * 0.88, y + s * 0.55),
            (x + s, y + s * 0.18),
            (x + s * 0.24, y + s * 0.18),
        ],
        fill=color,
        width=lw,
        joint="curve",
    )
    r = s * 0.09
    for cx in (x + s * 0.40, x + s * 0.80):
        draw.ellipse((cx - r, y + s * 0.72 - r, cx + r, y + s * 0.72 + r), fill=color)


def _split_cta_cart_lines(cta_text: str) -> tuple[str, str]:
    """Parses CTA text into (italic line 1, uppercase line 2) for Fran's TikTok Shop orange cart arrow."""
    clean = strip_emojis(cta_text)
    if "|" in clean:
        parts = [p.strip() for p in clean.split("|") if p.strip()]
        if len(parts) >= 2:
            return parts[0], parts[1].upper()

    low = _normalize_ascii(clean)
    if "carrinho" in low:
        idx = low.find("carrinho")
        prefix = clean[:idx].strip(" :-–—•")
        if not prefix:
            prefix = "clica aqui no"
        return prefix.lower(), "CARRINHO LARANJA"

    if clean:
        return clean.lower()[:28], "CARRINHO LARANJA"
    return "clica aqui no", "CARRINHO LARANJA"


def render_fran_cart_arrow_pngs(
    cta_text: str,
    txt_output_path: Path,
    arrow_output_path: Path,
    ponta_y: int = 1478,
    seta_x: int = 175,
    margin_x: int = 84,
    shadow_strength: float = 1.0,
) -> dict[str, int | str]:
    """
    Adapts Fran's exact seta_carrinho.py (28/11) for TikTok Shop:
      - Text block (left-aligned above the orange cart): Cormorant Italic 700 + Montserrat 800 UPPERCASE + cart icon
      - Orange (#FF7A1A) downward arrow with crisp white outline & soft shadow pointing straight at x=175, y=1478
    Returns paths and exact pixel placement coordinates for native FFmpeg animated overlay!
    """
    l1, l2 = _split_cta_cart_lines(cta_text)

    # 1. Text + minimalist cart icon block
    f1, _ = _fit_font(l1, lambda z: font_serif_italic(z, 700), 74, tracking=0, max_width=860, min_size=42)
    f2, _ = _fit_font(l2, lambda z: font_sans(z, 800), 50, tracking=4, max_width=760, min_size=30)
    tmp = ImageDraw.Draw(Image.new("RGBA", (1, 1)))
    block_h = 210
    txt_img = Image.new("RGBA", (VIDEO_W, block_h), (0, 0, 0, 0))
    d = ImageDraw.Draw(txt_img)
    d.text((margin_x, 28), l1, font=f1, fill=(255, 255, 255, 255))

    x = float(margin_x)
    y2 = 116
    for ch in l2:
        d.text((x, y2), ch, font=f2, fill=(255, 255, 255, 255))
        x += tmp.textlength(ch, font=f2) + 4
    _draw_cart_icon(d, int(x + 18), y2 + 4, 58, (255, 255, 255, 255))

    txt_final = apply_fran_shadow(txt_img, shadow_strength=shadow_strength)
    txt_output_path.parent.mkdir(parents=True, exist_ok=True)
    txt_final.save(txt_output_path)
    txt_top_y = ponta_y - 150 - block_h + 20

    # 2. Orange arrow (#FF7A1A) with crisp white outline + soft shadow (generous padding so blur never clips!)
    pad = 40
    core_w, core_h = 150, 170
    aw, ah = core_w + pad * 2, core_h + pad * 2
    arrow_raw = Image.new("RGBA", (aw, ah), (0, 0, 0, 0))
    da = ImageDraw.Draw(arrow_raw)
    cx = aw // 2
    shaft = 30
    head_w = 104
    head_h = 62
    da.rounded_rectangle(
        (cx - shaft // 2, pad + 18, cx + shaft // 2, pad + core_h - head_h - 14),
        radius=shaft // 2,
        fill=ORANGE_CART_RGB + (255,),
    )
    da.polygon(
        [
            (cx - head_w // 2, pad + core_h - head_h - 22),
            (cx + head_w // 2, pad + core_h - head_h - 22),
            (cx, pad + core_h - 14),
        ],
        fill=ORANGE_CART_RGB + (255,),
    )
    alpha = np.array(arrow_raw)[..., 3]
    border = np.array(Image.fromarray(alpha).filter(ImageFilter.MaxFilter(7)))
    bordered = Image.new("RGBA", (aw, ah), (255, 255, 255, 0))
    bordered.putalpha(Image.fromarray(border))
    bordered.alpha_composite(arrow_raw)
    arrow_final = apply_fran_shadow(bordered, shadow_strength=shadow_strength)
    arrow_output_path.parent.mkdir(parents=True, exist_ok=True)
    arrow_final.save(arrow_output_path)

    arrow_x = seta_x - aw // 2
    arrow_y = ponta_y - (pad + core_h - 14)

    return {
        "txt_path": str(txt_output_path),
        "txt_x": 0,
        "txt_y": int(txt_top_y),
        "arrow_path": str(arrow_output_path),
        "arrow_x": int(arrow_x),
        "arrow_y": int(arrow_y),
    }
