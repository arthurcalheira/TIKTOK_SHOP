from __future__ import annotations

import hashlib
import json
import logging
import re
import shutil
import subprocess
import tempfile
import time
import urllib.request
from datetime import datetime, timezone
from difflib import SequenceMatcher
from pathlib import Path
from typing import Any

from sqlalchemy.orm import Session

from app.config import get_settings
from app.models import Piece, ScheduleSlot, VideoVariation
from app.services.utils import get_runtime_setting, slugify

logger = logging.getLogger(__name__)


def _find_creatok_bin() -> str | None:
    return shutil.which("creatok")


def _run_creatok(args: list[str], timeout_sec: int = 180) -> dict[str, Any]:
    """Executes the official @creatok/cli binary and parses its JSON output."""
    bin_path = _find_creatok_bin()
    if not bin_path:
        raise RuntimeError(
            "CreatOK CLI não instalado. Instale na VPS com: npm install -g @creatok/cli@latest"
        )
    cmd = [bin_path, *args]
    proc = subprocess.run(cmd, capture_output=True, text=True, timeout=timeout_sec)
    raw = (proc.stdout or "").strip() or (proc.stderr or "").strip()

    parsed: dict[str, Any] = {}
    if raw:
        # Parse last JSON object in output (in case CLI prints notices before JSON)
        try:
            parsed = json.loads(raw)
        except json.JSONDecodeError:
            idx = raw.find("{")
            if idx >= 0:
                try:
                    parsed = json.loads(raw[idx:])
                except json.JSONDecodeError:
                    parsed = {"ok": proc.returncode == 0, "raw_output": raw}
            else:
                parsed = {"ok": proc.returncode == 0, "raw_output": raw}

    if proc.returncode != 0 or parsed.get("ok") is False:
        err_obj = parsed.get("error") if isinstance(parsed.get("error"), dict) else {}
        msg = err_obj.get("message") or parsed.get("message") or raw[-500:] or f"Exit {proc.returncode}"
        issues = err_obj.get("issues") or (err_obj.get("data") or {}).get("issues") if isinstance(err_obj.get("data"), dict) else err_obj.get("issues")
        if issues:
            msg = f"{msg} | Detalhes: {json.dumps(issues, ensure_ascii=False)[:350]}"
        elif err_obj.get("reason"):
            msg = f"{msg} ({err_obj.get('reason')})"
        raise RuntimeError(f"CreatOK CLI erro ({' '.join(args[:3])}): {msg}")

    return parsed


def creatok_status(db: Session) -> dict[str, Any]:
    """Checks CLI availability, OAuth login state, and connected TikTok Shop accounts."""
    bin_path = _find_creatok_bin()
    saved_uid = get_runtime_setting(db, "creatok_connection_uid", "").strip()
    if not bin_path:
        return {
            "cli_installed": False,
            "authenticated": False,
            "connection_uid": saved_uid,
            "connections": [],
            "hint": "Rode: npm install -g @creatok/cli@latest && creatok auth login --no-browser",
        }

    authenticated = False
    credential_kind = None
    try:
        auth_res = _run_creatok(["auth", "status"], timeout_sec=15)
        data = auth_res.get("data") or {}
        authenticated = bool(data.get("authenticated") or data.get("logged_in") or data.get("credential_kind"))
        credential_kind = data.get("credential_kind")
    except Exception as exc:  # noqa: BLE001
        return {
            "cli_installed": True,
            "authenticated": False,
            "connection_uid": saved_uid,
            "connections": [],
            "error": str(exc),
        }

    connections: list[dict[str, Any]] = []
    if authenticated:
        try:
            connections = list_creatok_connections()
        except Exception as exc:  # noqa: BLE001
            logger.warning("Falha ao listar conexões CreatOK: %s", exc)

    effective_uid = saved_uid
    if not effective_uid and connections:
        # Prefer TikTok Shop / Brazil connection automatically if only one exists
        shop_conns = [c for c in connections if "shop" in str(c.get("platform", "")).lower() or c.get("region") == "BR"]
        chosen = shop_conns[0] if shop_conns else connections[0]
        effective_uid = str(chosen.get("uid") or chosen.get("connection_uid") or "")

    return {
        "cli_installed": True,
        "authenticated": authenticated,
        "credential_kind": credential_kind,
        "connection_uid": effective_uid,
        "connections": connections,
    }


def _extract_list(payload: dict[str, Any], *keys: str) -> list[dict[str, Any]]:
    data = payload.get("data")
    if isinstance(data, list):
        return data
    if isinstance(data, dict):
        for k in keys:
            val = data.get(k)
            if isinstance(val, list):
                return val
    for k in keys:
        val = payload.get(k)
        if isinstance(val, list):
            return val
    return []


def list_creatok_connections() -> list[dict[str, Any]]:
    res = _run_creatok(["publish", "connection", "list"], timeout_sec=30)
    raw_items = _extract_list(res, "connections", "items", "accounts")
    normalized: list[dict[str, Any]] = []
    for item in raw_items:
        uid = item.get("connection_uid") or item.get("uid") or item.get("id") or ""
        normalized.append(
            {
                "uid": str(uid),
                "name": item.get("display_name") or item.get("account_name") or item.get("handle") or item.get("name") or str(uid),
                "platform": item.get("platform") or item.get("channel") or "tiktok_shop",
                "region": item.get("region") or item.get("country") or "",
                "status": item.get("status") or "active",
            }
        )
    return normalized


def resolve_connection_uid(db: Session, explicit_uid: str | None = None) -> str:
    uid = (explicit_uid or get_runtime_setting(db, "creatok_connection_uid", "")).strip()
    if uid:
        return uid
    conns = list_creatok_connections()
    if not conns:
        raise RuntimeError(
            "Nenhuma conta TikTok Shop conectada no CreatOK. Conecte em creatok.ai/tiktok-shop-video-publisher."
        )
    shop_conns = [c for c in conns if "shop" in str(c.get("platform", "")).lower()]
    chosen = shop_conns[0] if shop_conns else conns[0]
    return str(chosen["uid"])


def sync_and_list_products(
    db: Session,
    connection_uid: str | None = None,
    refresh: bool = False,
    query: str | None = None,
    source: str | None = None,
) -> dict[str, Any]:
    """Lists publishable products from Fran's TikTok Shop Showcase / Shop catalog via CreatOK."""
    uid = resolve_connection_uid(db, connection_uid)
    sync_tracking_id = None
    if refresh:
        try:
            s_res = _run_creatok(["publish", "product", "sync", "--connection", uid], timeout_sec=45)
            sync_tracking_id = (s_res.get("data") or {}).get("tracking_id")
        except Exception as exc:  # noqa: BLE001
            logger.warning("Product sync warning: %s", exc)

    args = [
        "publish",
        "product",
        "list",
        "--connection",
        uid,
        "--eligibility",
        "publishable",
        "--page-size",
        "100",
    ]
    if source:
        args += ["--source", source]
    if query:
        args += ["--query", query]

    res = _run_creatok(args, timeout_sec=45)
    raw_items = _extract_list(res, "products", "items")

    # Fallback: try showcase source explicitly if default returned empty
    if not raw_items and not source:
        try:
            res2 = _run_creatok(
                ["publish", "product", "list", "--connection", uid, "--source", "showcase", "--page-size", "100"],
                timeout_sec=45,
            )
            raw_items = _extract_list(res2, "products", "items")
        except Exception:  # noqa: BLE001
            pass

    products = [_normalize_creatok_product(item, default_source=source or "showcase") for item in raw_items]
    return {
        "connection_uid": uid,
        "sync_tracking_id": sync_tracking_id,
        "count": len(products),
        "products": products,
    }


def _extract_product_image(item: dict[str, Any]) -> str:
    """Extracts the primary product photo URL from any CreatOK / TikTok Shop product shape."""
    direct_keys = (
        "image_url",
        "main_image_url",
        "cover_url",
        "thumbnail_url",
        "thumb_url",
        "img_url",
        "pic_url",
        "product_image",
        "image",
        "cover",
    )
    for k in direct_keys:
        val = item.get(k)
        if isinstance(val, str) and val.startswith("http"):
            return val
        if isinstance(val, dict):
            for subk in ("url", "thumb_url", "src"):
                sv = val.get(subk)
                if isinstance(sv, str) and sv.startswith("http"):
                    return sv
            for listk in ("url_list", "urls", "thumb_urls"):
                lv = val.get(listk)
                if isinstance(lv, list) and lv and isinstance(lv[0], str) and lv[0].startswith("http"):
                    return lv[0]

    for list_key in ("main_images", "images", "product_images", "thumbnails", "pictures"):
        arr = item.get(list_key)
        if isinstance(arr, list):
            for entry in arr:
                if isinstance(entry, str) and entry.startswith("http"):
                    return entry
                if isinstance(entry, dict):
                    for subk in ("url", "thumb_url", "image_url", "src"):
                        sv = entry.get(subk)
                        if isinstance(sv, str) and sv.startswith("http"):
                            return sv
                    for listk in ("url_list", "urls", "thumb_urls"):
                        lv = entry.get(listk)
                        if isinstance(lv, list) and lv and isinstance(lv[0], str) and lv[0].startswith("http"):
                            return lv[0]

    # Deep fallback: find first likely image URL inside nested metadata
    def _scan(obj: Any, depth: int = 0) -> str:
        if depth > 3:
            return ""
        if isinstance(obj, str) and obj.startswith("http"):
            low = obj.lower()
            if any(tok in low for tok in (".jpg", ".jpeg", ".png", ".webp", "tiktokcdn", "ibytedtos", "image", "tos-")):
                return obj
        elif isinstance(obj, dict):
            for v in obj.values():
                found = _scan(v, depth + 1)
                if found:
                    return found
        elif isinstance(obj, list):
            for v in obj[:5]:
                found = _scan(v, depth + 1)
                if found:
                    return found
        return ""

    return _scan(item)


_PT_STOPWORDS = {"de", "da", "do", "das", "dos", "e", "em", "com", "para", "pra", "no", "na", "o", "a"}


def _meaningful_tokens(text: str) -> set[str]:
    return {t for t in slugify(text).split("-") if len(t) > 1 and t not in _PT_STOPWORDS}


    # (helper functions end)


def _normalize_creatok_product(item: dict[str, Any], default_source: str = "showcase") -> dict[str, Any]:
    pid = item.get("product_id") or item.get("id") or ""
    title = item.get("product_title") or item.get("title") or item.get("name") or str(pid)
    raw_price = item.get("price") or item.get("sale_price") or item.get("display_price") or ""
    if isinstance(raw_price, dict):
        currency = raw_price.get("currency") or ""
        amount = (
            raw_price.get("sale_price")
            or raw_price.get("formatted")
            or raw_price.get("amount")
            or raw_price.get("min_price")
            or raw_price.get("original_price")
            or ""
        )
        price_str = f"{currency} {amount}".strip()
    else:
        price_str = str(raw_price) if raw_price else ""

    shop_obj = item.get("shop") if isinstance(item.get("shop"), dict) else {}
    shop_name = (
        item.get("shop_name")
        or item.get("seller_name")
        or item.get("store_name")
        or shop_obj.get("name")
        or ""
    )
    return {
        "product_id": str(pid),
        "product_title": str(title),
        "price": price_str,
        "image_url": _extract_product_image(item),
        "shop_name": str(shop_name),
        "source": item.get("source") or default_source,
    }


def auto_match_piece_product(piece_name: str, products: list[dict[str, Any]]) -> dict[str, Any] | None:
    """
    Safely fuzzy-matches a Drive folder piece name (e.g. 'Calça Aladim') to Fran's Showcase product.
    Refuses to auto-link when confidence is low (<0.68) or when two products tie closely (ambiguous),
    avoiding attaching the wrong TikTok Shop cart item!
    """
    if not products:
        return None
    target_tokens = _meaningful_tokens(piece_name)
    target_norm = slugify(piece_name)
    if not target_tokens:
        return None

    scored: list[tuple[float, dict[str, Any]]] = []
    for prod in products:
        title = str(prod.get("product_title") or prod.get("title") or "")
        p_norm = slugify(title)
        p_tokens = _meaningful_tokens(title)
        overlap = len(target_tokens & p_tokens) / max(len(target_tokens), 1)
        seq = SequenceMatcher(None, target_norm, p_norm).ratio()
        score = (overlap * 0.65) + (seq * 0.35)
        if target_norm and target_norm in p_norm:
            score += 0.25
        scored.append((score, prod))

    scored.sort(key=lambda x: x[0], reverse=True)
    best_score, best_item = scored[0]
    if best_score < 0.68:
        return None
    if len(scored) > 1 and (best_score - scored[1][0]) < 0.08:
        # Ambiguous (e.g., two very similar dresses) -> let user pick visually with photo
        return None
    return best_item


_BRAZIL_TRENDING_CACHE: dict[str, Any] = {"ts": 0.0, "tracks": []}


def _parse_tokchart_table(html_body: str, limit: int = 10) -> list[dict[str, Any]]:
    """Parses TokChart's daily Brazil trending songs table cleanly via stdlib HTMLParser."""
    from html.parser import HTMLParser

    class _TableParser(HTMLParser):
        def __init__(self) -> None:
            super().__init__()
            self.in_tr = False
            self.in_cell = False
            self.cur_row: list[list[str]] = []
            self.cur_cell: list[str] = []
            self.rows: list[list[list[str]]] = []

        def handle_starttag(self, tag: str, attrs):
            if tag == "tr":
                self.in_tr = True
                self.cur_row = []
            elif self.in_tr and tag in ("td", "th"):
                self.in_cell = True
                self.cur_cell = []

        def handle_endtag(self, tag: str):
            if tag in ("td", "th") and self.in_cell:
                self.in_cell = False
                self.cur_row.append([p for p in self.cur_cell if p])
            elif tag == "tr" and self.in_tr:
                self.in_tr = False
                if self.cur_row:
                    self.rows.append(self.cur_row)

        def handle_data(self, data: str):
            if self.in_cell:
                txt = re.sub(r"\s+", " ", data).strip()
                if txt:
                    self.cur_cell.append(txt)

    parser = _TableParser()
    parser.feed(html_body)

    tracks: list[dict[str, Any]] = []
    seen: set[str] = set()
    for row in parser.rows:
        if len(row) < 3:
            continue
        rank_text = " ".join(row[0]).strip()
        if not re.match(r"^\d+\b", rank_text):
            continue
        song_parts = row[1]
        if not song_parts:
            continue
        title = song_parts[0].strip()
        artist = song_parts[1].strip() if len(song_parts) > 1 else ""
        genre = " ".join(row[2]).strip() if len(row) > 2 else ""
        growth = " ".join(row[4]).strip() if len(row) > 4 else ""
        if not title or title.lower() in seen:
            continue
        seen.add(title.lower())
        tracks.append(
            {
                "title": title,
                "artist": artist,
                "genre": "" if genre in ("–", "-") else genre,
                "growth": growth,
                "source": "TokChart TikTok BR",
            }
        )
        if len(tracks) >= limit:
            break
    return tracks


def _fetch_apple_music_brazil(limit: int = 12) -> list[dict[str, Any]]:
    """Fetches Apple Music Brazil Top Songs from Apple's official free public JSON RSS API."""
    url = f"https://rss.marketingtools.apple.com/api/v2/br/music/most-played/{max(10, limit)}/songs.json"
    req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0"})
    try:
        with urllib.request.urlopen(req, timeout=10) as resp:
            data = json.loads(resp.read().decode("utf-8", errors="ignore"))
        results = (data.get("feed") or {}).get("results") or []
        out: list[dict[str, Any]] = []
        for item in results[:limit]:
            name = str(item.get("name") or "").strip()
            artist = str(item.get("artistName") or "").strip()
            if name:
                out.append(
                    {
                        "title": name,
                        "artist": artist,
                        "genre": "",
                        "growth": "",
                        "source": "Top Brasil (Apple)",
                    }
                )
        return out
    except Exception as exc:  # noqa: BLE001
        logger.debug("Apple Music BR indisponível: %s", exc)
        return []


def _fetch_deezer_brazil(limit: int = 12) -> list[dict[str, Any]]:
    """Fetches Deezer Official Top Brazil playlist tracks (free public JSON API, no auth)."""
    url = f"https://api.deezer.com/playlist/1111141961/tracks?limit={max(10, limit)}"
    req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0"})
    try:
        with urllib.request.urlopen(req, timeout=10) as resp:
            data = json.loads(resp.read().decode("utf-8", errors="ignore"))
        items = data.get("data") or []
        out: list[dict[str, Any]] = []
        for item in items[:limit]:
            name = str(item.get("title_short") or item.get("title") or "").strip()
            artist = str((item.get("artist") or {}).get("name") or "").strip()
            if name:
                out.append(
                    {
                        "title": name,
                        "artist": artist,
                        "genre": "",
                        "growth": "",
                        "source": "Top Brasil (Deezer)",
                    }
                )
        return out
    except Exception as exc:  # noqa: BLE001
        logger.debug("Deezer Top BR indisponível: %s", exc)
        return []


def fetch_tokchart_brazil(limit: int = 16) -> list[dict[str, Any]]:
    """
    Fetches live trending songs in Brazil from 100% free public sources (cached 30 min):
      1) TokChart TikTok Brazil Daily Chart (actual TikTok BR rising songs)
      2) Apple Music Top Brasil JSON (official Apple Marketing Tools RSS)
      3) Deezer Top Brazil JSON fallback
    """
    now = time.time()
    cached = _BRAZIL_TRENDING_CACHE.get("tracks") or []
    if cached and (now - float(_BRAZIL_TRENDING_CACHE.get("ts") or 0.0)) < 1800:
        return cached[:limit]

    combined: list[dict[str, Any]] = []
    seen: set[str] = set()

    def _add(items: list[dict[str, Any]]) -> None:
        for t in items:
            key = slugify(t.get("title", ""))
            if not key or key in seen:
                continue
            seen.add(key)
            combined.append(t)

    # 1. TokChart TikTok Brazil
    try:
        req = urllib.request.Request(
            "https://tokchart.com/pt-br/musicas-do-tiktok",
            headers={
                "User-Agent": (
                    "Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 "
                    "(KHTML, like Gecko) Chrome/126.0.0.0 Safari/537.36"
                ),
                "Accept-Language": "pt-BR,pt;q=0.9",
            },
        )
        with urllib.request.urlopen(req, timeout=10) as resp:
            body = resp.read().decode("utf-8", errors="ignore")
        _add(_parse_tokchart_table(body, limit=10))
    except Exception as exc:  # noqa: BLE001
        logger.debug("TokChart BR indisponível: %s", exc)

    # 2. Apple Music Top Brasil (official free JSON)
    if len(combined) < limit:
        _add(_fetch_apple_music_brazil(limit=12))

    # 3. Deezer Top Brasil fallback if still sparse
    if len(combined) < 8:
        _add(_fetch_deezer_brazil(limit=12))

    if combined:
        _BRAZIL_TRENDING_CACHE["ts"] = now
        _BRAZIL_TRENDING_CACHE["tracks"] = combined

    return combined[:limit]


def get_trending_and_searchable_music(
    db: Session,
    connection_uid: str | None = None,
    query: str | None = None,
) -> dict[str, Any]:
    """
    Returns official selectable TikTok Shop music via CreatOK CLI.
    If `publish music trending` requires a paid CreatOK plan, automatically falls back
    to `publish music search --region BR` so free-plan workspaces still load official Shop music!
    """
    official_items: list[dict[str, Any]] = []
    creatok_error: str | None = None
    music_source = "none"

    if _find_creatok_bin():
        try:
            uid = resolve_connection_uid(db, connection_uid)
            if query and query.strip():
                res = _run_creatok(
                    [
                        "publish",
                        "music",
                        "search",
                        "--connection",
                        uid,
                        "--query",
                        query.strip(),
                        "--region",
                        "BR",
                        "--page-size",
                        "20",
                    ],
                    timeout_sec=35,
                )
                official_items = _extract_list(res, "items", "music", "tracks", "songs")
                music_source = "search"
            else:
                try:
                    res = _run_creatok(
                        ["publish", "music", "trending", "--connection", uid],
                        timeout_sec=35,
                    )
                    official_items = _extract_list(res, "items", "music", "tracks", "songs")
                    music_source = "trending"
                except Exception as trend_exc:  # noqa: BLE001
                    logger.info("CreatOK music trending indisponível (%s) — usando busca oficial BR.", trend_exc)
                    res = _run_creatok(
                        [
                            "publish",
                            "music",
                            "search",
                            "--connection",
                            uid,
                            "--query",
                            "aesthetic",
                            "--region",
                            "BR",
                            "--page-size",
                            "20",
                        ],
                        timeout_sec=35,
                    )
                    official_items = _extract_list(res, "items", "music", "tracks", "songs")
                    music_source = "search_fallback"
        except Exception as exc:  # noqa: BLE001
            creatok_error = str(exc)

    radar_br = fetch_tokchart_brazil(limit=10)
    return {
        "official_selectable_music": official_items,
        "tokchart_brazil_radar": radar_br,
        "music_source": music_source,
        "creatok_error": creatok_error,
    }


def build_creatok_shop_envelope(
    connection_uid: str,
    idempotency_key: str,
    file_id: str,
    file_kind: str,
    product_id: str,
    product_title: str,
    caption: str,
    audio_mode: str,
    scheduled_at_utc: datetime | None = None,
    selected_music: dict[str, Any] | None = None,
) -> dict[str, Any]:
    """
    Builds the strict snake_case CreatOK `tiktok_shop_video` submit envelope.
    IMPORTANT:
      - Always sets `is_ai_generated: false` (real recordings of Fran wearing real clothes).
      - Uses `timezone: "BRT"` for Brazil schedule dispatch (60s to 30 days ahead).
      - Protects Fran's voice: NEVER attaches `selected_music` on `clean_voice` videos because
        TikTok library music can cover original speech/voiceover!
    """
    provider_options: dict[str, Any] = {
        "product_id": str(product_id),
        "product_title": str(product_title)[:200],
        "title": (caption or product_title)[:2200],
        "is_ai_generated": False,
    }

    # Only attach selectable TikTok library music on visual/muted videos so voiceovers stay intact
    if selected_music and audio_mode != "clean_voice":
        provider_options["selected_music"] = selected_music

    envelope: dict[str, Any] = {
        "kind": "tiktok_shop_video",
        "connection_uid": str(connection_uid),
        "idempotency_key": str(idempotency_key),
        "timezone": "BRT",
        "media": {
            "file_id": str(file_id),
            "file_kind": str(file_kind or "video_file"),
        },
        "provider_options": provider_options,
    }

    if scheduled_at_utc is not None:
        dt = scheduled_at_utc
        if dt.tzinfo is None:
            dt = dt.replace(tzinfo=timezone.utc)
        now_ms = int(time.time() * 1000)
        target_ms = int(dt.timestamp() * 1000)
        # CreatOK allows 60 seconds to 30 days in the future
        min_ms = now_ms + 90 * 1000
        max_ms = now_ms + 29 * 86400 * 1000
        if target_ms >= min_ms:
            envelope["schedule"] = {"at": min(target_ms, max_ms)}

    return envelope


def _extract_creatok_video_asset(asset_res: dict[str, Any], local_path: Path) -> dict[str, Any]:
    """
    Normalizes the output of `creatok assets create` into the exact snake_case video Asset JSON
    required by `creatok publish video prepare` (requires object_key, file_size, and file_name).
    """
    candidates: list[dict[str, Any]] = []

    def _walk(obj: Any) -> None:
        if isinstance(obj, dict):
            candidates.append(obj)
            for v in obj.values():
                _walk(v)
        elif isinstance(obj, list):
            for item in obj:
                _walk(item)

    _walk(asset_res)

    chosen: dict[str, Any] = {}
    for d in candidates:
        if d.get("object_key") or d.get("objectKey") or d.get("oss_key"):
            chosen = dict(d)
            break

    if not chosen:
        data = asset_res.get("data")
        if isinstance(data, dict):
            chosen = dict(data.get("asset") if isinstance(data.get("asset"), dict) else data)
        else:
            chosen = dict(asset_res)

    object_key = (
        chosen.get("object_key")
        or chosen.get("objectKey")
        or chosen.get("oss_key")
        or chosen.get("key")
    )
    if not object_key:
        for d in candidates:
            object_key = d.get("object_key") or d.get("objectKey") or d.get("oss_key")
            if object_key:
                break

    if not object_key:
        raise RuntimeError(
            "CreatOK assets create não retornou object_key. Resposta recebida: "
            f"{json.dumps(asset_res, ensure_ascii=False)[:450]}"
        )

    file_size = chosen.get("file_size") or chosen.get("fileSize") or chosen.get("size")
    file_name = (
        chosen.get("file_name")
        or chosen.get("fileName")
        or chosen.get("filename")
        or chosen.get("name")
    )

    normalized = dict(chosen)
    normalized["object_key"] = str(object_key)
    normalized["file_size"] = int(file_size) if file_size else int(local_path.stat().st_size)
    normalized["file_name"] = str(file_name or local_path.name)
    return normalized


def publish_variation_via_creatok(
    db: Session,
    variation: VideoVariation,
    slot: ScheduleSlot | None = None,
    connection_uid: str | None = None,
    product_id: str | None = None,
    product_title: str | None = None,
    selected_music: dict[str, Any] | None = None,
    publish_now: bool = False,
) -> dict[str, Any]:
    """
    Full automated TikTok Shop publishing via official @creatok/cli:
      1) Upload rendered MP4 via `creatok assets create --type video --purpose tiktok_shop_publish`
      2) Prepare Shop `file_id` via `creatok publish video prepare`
      3) Resolve Showcase product_id (piece mapping or auto-match) and optional trending music for visuals
      4) Submit scheduled Shop video via `creatok publish job submit` (with Orange Cart + BRT timezone)
    """
    if not variation.render_path or not Path(variation.render_path).exists():
        raise FileNotFoundError(f"MP4 renderizado não encontrado para variação #{variation.id}.")

    piece = db.get(Piece, variation.piece_id)
    if piece is None:
        raise ValueError(f"Peça #{variation.piece_id} não encontrada.")

    uid = resolve_connection_uid(db, connection_uid)

    # Resolve Showcase product_id & product_title
    pid = (product_id or piece.creatok_product_id or "").strip()
    ptitle = (product_title or piece.creatok_product_title or "").strip()
    if not pid:
        catalog = sync_and_list_products(db, connection_uid=uid, refresh=False)
        matched = auto_match_piece_product(piece.name, catalog["products"])
        if matched:
            pid = matched["product_id"]
            ptitle = matched["product_title"]
            piece.creatok_product_id = pid
            piece.creatok_product_title = ptitle
            db.commit()
        else:
            raise RuntimeError(
                f"Peça '{piece.name}' ainda não está vinculada a um produto do carrinho no CreatOK. "
                "Clique em 'Vincular Carrinho' na aba Carrinhos ou informe product_id."
            )
    if not ptitle:
        ptitle = piece.product_hint or piece.name

    # Prefer user-chosen music on the variation; otherwise auto-pick official music for muted visual videos
    music_obj = selected_music
    if music_obj is None and variation.audio_mode != "clean_voice" and variation.creatok_music_json:
        try:
            saved_m = json.loads(variation.creatok_music_json)
            if isinstance(saved_m, dict) and saved_m:
                music_obj = saved_m
        except Exception:  # noqa: BLE001
            pass

    auto_music = get_runtime_setting(
        db, "creatok_auto_music_visuals", str(get_settings().creatok_auto_music_visuals)
    ).lower() in ("1", "true", "yes")
    if music_obj is None and auto_music and variation.audio_mode != "clean_voice":
        try:
            m_res = get_trending_and_searchable_music(db, connection_uid=uid)
            official = m_res.get("official_selectable_music") or []
            if official:
                # Prefer full songs (>= 20s, not short 'original sound' clips) when available
                good = [
                    m for m in official
                    if int(float(m.get("duration") or 30)) >= 20
                    and "original sound" not in str(m.get("title") or "").lower()
                ]
                pool = good or official
                music_obj = pool[variation.id % min(len(pool), 10)]
        except Exception as exc:  # noqa: BLE001
            logger.warning("Não foi possível buscar música oficial no CreatOK: %s", exc)

    # Build final caption + hashtags
    hashtags = json.loads(variation.hashtags_json or "[]")
    full_caption = (variation.caption or "").strip()
    if hashtags:
        full_caption = f"{full_caption}\n\n{' '.join(hashtags)}".strip()

    op_prefix = f"fran-v{variation.id}-{int(time.time())}"
    local_mp4 = Path(variation.render_path).resolve()

    # Step 1: Create formal video Asset in CreatOK
    asset_res = _run_creatok(
        [
            "assets",
            "create",
            "--type",
            "video",
            "--file",
            str(local_mp4),
            "--purpose",
            "tiktok_shop_publish",
        ],
        timeout_sec=300,
    )
    asset_payload = _extract_creatok_video_asset(asset_res, local_mp4)

    with tempfile.TemporaryDirectory(prefix="creatok_pub_") as tmp_dir:
        tmp = Path(tmp_dir)
        asset_json = tmp / "asset.json"
        asset_json.write_text(json.dumps(asset_payload, ensure_ascii=False), encoding="utf-8")

        # Step 2: Prepare Shop video file_id
        prep_res = _run_creatok(
            [
                "publish",
                "video",
                "prepare",
                "--connection",
                uid,
                "--file",
                str(asset_json),
                "--operation-id",
                f"{op_prefix}-prep",
            ],
            timeout_sec=300,
        )
        prep_data = prep_res.get("data") or {}
        file_id = prep_data.get("file_id") or (prep_data.get("media") or {}).get("file_id")
        file_kind = prep_data.get("file_kind") or (prep_data.get("media") or {}).get("file_kind") or "video_file"
        if not file_id:
            raise RuntimeError(f"CreatOK video prepare não retornou file_id: {prep_res}")

        # Step 3: Build & submit scheduled Shop video envelope
        sched_dt = None if publish_now else (slot.scheduled_at if slot else None)
        idem_seed = f"{uid}:{variation.id}:{pid}:{sched_dt.isoformat() if sched_dt else 'now'}"
        idem_key = f"fran_{variation.id}_{hashlib.sha256(idem_seed.encode()).hexdigest()[:16]}"

        envelope = build_creatok_shop_envelope(
            connection_uid=uid,
            idempotency_key=idem_key,
            file_id=str(file_id),
            file_kind=str(file_kind),
            product_id=pid,
            product_title=ptitle,
            caption=full_caption,
            audio_mode=variation.audio_mode,
            scheduled_at_utc=sched_dt,
            selected_music=music_obj,
        )
        env_json = tmp / "envelope.json"
        env_json.write_text(json.dumps(envelope, ensure_ascii=False, indent=2), encoding="utf-8")

        sub_res = _run_creatok(
            [
                "publish",
                "job",
                "submit",
                "--file",
                str(env_json),
                "--operation-id",
                f"{op_prefix}-submit",
            ],
            timeout_sec=120,
        )

    job_data = (sub_res.get("data") or {}).get("job") or sub_res.get("data") or {}
    job_id = str(job_data.get("job_id") or job_data.get("id") or idem_key)
    music_title = None
    if isinstance(music_obj, dict):
        music_title = music_obj.get("title") or music_obj.get("name") or music_obj.get("music_name")

    if slot:
        slot.creatok_job_id = job_id
        slot.creatok_music_title = music_title
        slot.status = "scheduled_creatok" if "schedule" in envelope else "posted"
    variation.status = "delivered" if "schedule" in envelope else "posted"
    db.commit()

    return {
        "variation_id": variation.id,
        "connection_uid": uid,
        "product_id": pid,
        "product_title": ptitle,
        "music_title": music_title,
        "job_id": job_id,
        "scheduled": "schedule" in envelope,
        "schedule_at_ms": (envelope.get("schedule") or {}).get("at"),
    }
