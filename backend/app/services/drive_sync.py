from __future__ import annotations

import html
import logging
import re
import urllib.request
from dataclasses import dataclass
from pathlib import Path
from typing import Any

from sqlalchemy.orm import Session

from app.config import get_settings
from app.models import Piece, RawAsset
from app.services.utils import get_runtime_setting, safe_filename, slugify

logger = logging.getLogger(__name__)

VIDEO_EXTENSIONS = {".mov", ".mp4", ".m4v", ".webm", ".mkv", ".avi"}
IMAGE_EXTENSIONS = {".jpg", ".jpeg", ".png", ".heic", ".webp"}


@dataclass
class DriveEntry:
    file_id: str
    name: str
    kind: str  # folder | video | image | other


def extract_drive_folder_id(url_or_id: str) -> str:
    raw = (url_or_id or "").strip()
    if not raw:
        raise ValueError("URL ou ID da pasta do Google Drive está vazio.")
    patterns = [
        r"/folders/([a-zA-Z0-9_-]{10,})",
        r"[?&]id=([a-zA-Z0-9_-]{10,})",
    ]
    for pattern in patterns:
        match = re.search(pattern, raw)
        if match:
            return match.group(1)
    if re.fullmatch(r"[a-zA-Z0-9_-]{10,}", raw):
        return raw
    raise ValueError(f"Não consegui extrair o ID da pasta do Google Drive de: {raw}")


def _classify_tooltip(raw_tooltip: str) -> tuple[str, str]:
    """Parses Google Drive public HTML data-tooltip like 'IMG_0594.MOV Video' or 'Calça Aladim  Shared folder'."""
    text = html.unescape(raw_tooltip).strip()
    lower = text.lower()

    for suffix in ("shared folder", "folder", "pasta compartilhada", "pasta"):
        if lower.endswith(suffix):
            clean = text[: len(text) - len(suffix)].strip()
            return clean, "folder"

    for suffix, kind in (
        ("video", "video"),
        ("vídeo", "video"),
        ("image", "image"),
        ("imagem", "image"),
    ):
        if lower.endswith(f" {suffix}"):
            clean = text[: len(text) - len(suffix) - 1].strip()
            return clean, kind

    ext = Path(text).suffix.lower()
    if ext in VIDEO_EXTENSIONS:
        return text, "video"
    if ext in IMAGE_EXTENSIONS:
        return text, "image"
    return text, "other"


def _build_drive_api_service():
    """Returns authenticated Google Drive v3 service if credentials are configured, else None."""
    settings = get_settings()
    sa_file = settings.google_service_account_file.strip()
    if sa_file:
        sa_path = settings.resolve_path(sa_file)
        if sa_path.exists():
            from google.oauth2 import service_account
            from googleapiclient.discovery import build

            creds = service_account.Credentials.from_service_account_file(
                str(sa_path), scopes=["https://www.googleapis.com/auth/drive"]
            )
            return build("drive", "v3", credentials=creds, cache_discovery=False)

    oauth_file = settings.google_oauth_credentials_file.strip()
    token_path = settings.data_path / "google_drive_token.json"
    if oauth_file and token_path.exists():
        from google.oauth2.credentials import Credentials
        from googleapiclient.discovery import build

        creds = Credentials.from_authorized_user_file(
            str(token_path), scopes=["https://www.googleapis.com/auth/drive"]
        )
        return build("drive", "v3", credentials=creds, cache_discovery=False)

    return None


def list_drive_folder(folder_id: str) -> list[DriveEntry]:
    """Lists immediate children of a Drive folder via Drive API (if configured) or public HTML fallback."""
    service = _build_drive_api_service()
    if service is not None:
        return _list_via_api(service, folder_id)
    return _list_via_public_html(folder_id)


def _list_via_api(service: Any, folder_id: str) -> list[DriveEntry]:
    entries: list[DriveEntry] = []
    page_token: str | None = None
    while True:
        response = (
            service.files()
            .list(
                q=f"'{folder_id}' in parents and trashed = false",
                fields="nextPageToken, files(id, name, mimeType)",
                pageSize=200,
                pageToken=page_token,
            )
            .execute()
        )
        for item in response.get("files", []):
            mime = item.get("mimeType", "")
            name = item.get("name", "")
            ext = Path(name).suffix.lower()
            if mime == "application/vnd.google-apps.folder":
                kind = "folder"
            elif mime.startswith("video/") or ext in VIDEO_EXTENSIONS:
                kind = "video"
            elif mime.startswith("image/") or ext in IMAGE_EXTENSIONS:
                kind = "image"
            else:
                kind = "other"
            entries.append(DriveEntry(file_id=item["id"], name=name, kind=kind))
        page_token = response.get("nextPageToken")
        if not page_token:
            break
    return entries


def _list_via_public_html(folder_id: str) -> list[DriveEntry]:
    url = f"https://drive.google.com/drive/folders/{folder_id}"
    req = urllib.request.Request(
        url,
        headers={
            "User-Agent": (
                "Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 "
                "(KHTML, like Gecko) Chrome/126.0.0.0 Safari/537.36"
            )
        },
    )
    with urllib.request.urlopen(req, timeout=20) as resp:
        final_url = resp.geturl()
        body = resp.read().decode("utf-8", errors="ignore")

    if "accounts.google.com" in final_url:
        raise PermissionError(
            "A pasta do Google Drive está privada. Libere como 'Qualquer pessoa com o link (Leitor)' "
            "ou configure GOOGLE_SERVICE_ACCOUNT_FILE / OAuth no .env."
        )

    matches = re.findall(
        r'data-id="([a-zA-Z0-9_-]{15,})"[^>]*>.*?data-tooltip="([^"]+)"',
        body,
        re.S,
    )
    seen: set[str] = set()
    entries: list[DriveEntry] = []
    for fid, raw_tooltip in matches:
        if fid == folder_id or fid in seen:
            continue
        seen.add(fid)
        clean_name, kind = _classify_tooltip(raw_tooltip)
        entries.append(DriveEntry(file_id=fid, name=clean_name, kind=kind))
    return entries


def download_drive_file(file_id: str, dest_path: Path) -> Path:
    """Downloads a single file from Drive (authenticated API if configured, else gdown public)."""
    dest_path.parent.mkdir(parents=True, exist_ok=True)
    if dest_path.exists() and dest_path.stat().st_size > 0:
        return dest_path

    service = _build_drive_api_service()
    if service is not None:
        from googleapiclient.http import MediaIoBaseDownload

        request = service.files().get_media(fileId=file_id)
        with open(dest_path, "wb") as fh:
            downloader = MediaIoBaseDownload(fh, request)
            done = False
            while not done:
                _, done = downloader.next_chunk()
        return dest_path

    import gdown

    out = gdown.download(id=file_id, output=str(dest_path), quiet=True)
    if not out or not dest_path.exists() or dest_path.stat().st_size == 0:
        raise RuntimeError(
            f"Falha ao baixar arquivo {file_id} do Google Drive. Verifique se o link está público."
        )
    return dest_path


def upload_file_to_drive(local_path: Path, parent_folder_id: str, filename: str | None = None) -> str:
    """Uploads an edited MP4 or metadata file back to Google Drive (requires configured credentials)."""
    service = _build_drive_api_service()
    if service is None:
        raise RuntimeError(
            "Upload para o Google Drive requer GOOGLE_SERVICE_ACCOUNT_FILE ou OAuth configurado."
        )
    from googleapiclient.http import MediaFileUpload

    target_name = filename or local_path.name
    media = MediaFileUpload(str(local_path), resumable=True)
    body = {"name": target_name, "parents": [parent_folder_id]}
    created = service.files().create(body=body, media_body=media, fields="id").execute()
    return created["id"]


def sync_drive_root(
    db: Session,
    drive_url: str | None = None,
    download_files: bool = False,
    piece_filter: str | None = None,
    max_assets_per_piece: int | None = None,
) -> dict[str, Any]:
    """
    Scans the root Drive folder (subfolders = pieces, files inside = raw assets).
    Deduplicates strictly by drive_file_id so repeated filenames like IMG_2397.MOV never collide.
    """
    settings = get_settings()
    url = drive_url or get_runtime_setting(db, "default_drive_folder_url", settings.default_drive_folder_url)
    root_folder_id = extract_drive_folder_id(url)

    root_entries = list_drive_folder(root_folder_id)
    subfolders = [e for e in root_entries if e.kind == "folder"]
    direct_media = [e for e in root_entries if e.kind in ("video", "image")]

    # Support pointing directly to a single piece folder (contains videos directly)
    if not subfolders and direct_media:
        subfolders = [DriveEntry(file_id=root_folder_id, name=f"Peça {root_folder_id[:6]}", kind="folder")]

    pieces_added = 0
    assets_added = 0
    assets_downloaded = 0
    touched_pieces: list[Piece] = []

    filter_norm = slugify(piece_filter) if piece_filter else None

    for folder in subfolders:
        p_slug = slugify(folder.name)
        if filter_norm and filter_norm not in p_slug and piece_filter.lower() not in folder.name.lower():
            continue

        piece = db.query(Piece).filter(Piece.drive_folder_id == folder.file_id).first()
        if piece is None:
            piece = db.query(Piece).filter(Piece.slug == p_slug).first()
        if piece is None:
            piece = Piece(
                name=folder.name,
                slug=p_slug,
                drive_folder_id=folder.file_id,
                drive_url=f"https://drive.google.com/drive/folders/{folder.file_id}",
                product_hint=folder.name,
                status="discovered",
            )
            db.add(piece)
            db.flush()
            pieces_added += 1
        else:
            piece.drive_folder_id = folder.file_id
            piece.drive_url = f"https://drive.google.com/drive/folders/{folder.file_id}"

        touched_pieces.append(piece)

        children = (
            direct_media
            if folder.file_id == root_folder_id and direct_media
            else list_drive_folder(folder.file_id)
        )
        media_children = [c for c in children if c.kind in ("video", "image")]
        if max_assets_per_piece is not None:
            media_children = media_children[:max_assets_per_piece]

        folder_assets_added = 0
        folder_assets_downloaded = 0
        for entry in media_children:
            asset = db.query(RawAsset).filter(RawAsset.drive_file_id == entry.file_id).first()
            if asset is None:
                asset = RawAsset(
                    piece_id=piece.id,
                    drive_file_id=entry.file_id,
                    filename=entry.name,
                    media_type=entry.kind,
                    status="indexed",
                )
                db.add(asset)
                db.flush()
                assets_added += 1
                folder_assets_added += 1

            if download_files and (not asset.local_path or not Path(asset.local_path).exists()):
                owner_piece = db.get(Piece, asset.piece_id) or piece
                unique_name = f"{entry.file_id[:10]}_{safe_filename(entry.name)}"
                dest = settings.raw_dir / owner_piece.slug / unique_name
                download_drive_file(entry.file_id, dest)
                asset.local_path = str(dest)
                asset.status = "downloaded"
                assets_downloaded += 1
                folder_assets_downloaded += 1

        if folder_assets_added > 0:
            piece.status = "downloaded" if download_files else "discovered"
        elif download_files and folder_assets_downloaded > 0 and piece.status != "split":
            piece.status = "downloaded"

    db.commit()
    return {
        "root_folder_id": root_folder_id,
        "pieces_scanned": len(touched_pieces),
        "pieces_added": pieces_added,
        "assets_added": assets_added,
        "assets_downloaded": assets_downloaded,
        "piece_ids": [p.id for p in touched_pieces],
    }
