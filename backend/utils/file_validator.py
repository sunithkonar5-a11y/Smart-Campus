"""Safe file upload validation and storage helpers."""
from __future__ import annotations

import re
import uuid
from pathlib import Path
from typing import Set, Tuple

from fastapi import HTTPException, UploadFile, status

from backend.config import UPLOADS_DIR, settings

_SAFE_NAME_RE = re.compile(r"[^A-Za-z0-9._-]+")


def sanitize_filename(filename: str) -> str:
    """Strip path separators and unsafe characters from an uploaded filename."""
    base = Path(filename or "file").name
    cleaned = _SAFE_NAME_RE.sub("_", base).strip("._")
    return cleaned[:120] or "upload"


async def save_validated_upload(
    file: UploadFile,
    subdir: str,
    allowed_extensions: Set[str] | None = None,
) -> Tuple[str, str, str, int]:
    """
    Validate file extension & size and save under backend/uploads/<subdir>/.
    Returns (original_clean_name, relative_stored_path, file_extension, size_bytes).
    """
    if allowed_extensions is None:
        allowed_extensions = settings.ALLOWED_ATTACHMENT_EXTENSIONS

    clean_name = sanitize_filename(file.filename or "document")
    ext = Path(clean_name).suffix.lower()
    if ext not in allowed_extensions:
        allowed_str = ", ".join(sorted(e.lstrip(".").upper() for e in allowed_extensions))
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Unsupported file type '{ext or 'unknown'}'. Allowed formats: {allowed_str}.",
        )

    content = await file.read()
    size_bytes = len(content)
    if size_bytes == 0:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Uploaded file is empty.",
        )
    if size_bytes > settings.MAX_UPLOAD_SIZE_BYTES:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"File exceeds the maximum allowed size of {settings.MAX_UPLOAD_SIZE_MB} MB.",
        )

    target_dir = (UPLOADS_DIR / subdir).resolve()
    target_dir.mkdir(parents=True, exist_ok=True)
    stored_filename = f"{uuid.uuid4().hex}{ext}"
    full_path = (target_dir / stored_filename).resolve()

    if not str(full_path).startswith(str(target_dir)):
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Invalid upload path.")

    full_path.write_bytes(content)
    rel_path = f"{subdir}/{stored_filename}"
    return clean_name, rel_path, ext.lstrip(".").upper(), size_bytes


def resolve_upload_path(rel_path: str | None) -> Path | None:
    """Safely resolve a stored relative upload path inside UPLOADS_DIR."""
    if not rel_path:
        return None
    base = UPLOADS_DIR.resolve()
    target = (base / rel_path).resolve()
    if not str(target).startswith(str(base)) or not target.is_file():
        return None
    return target


def delete_upload_file(rel_path: str | None) -> None:
    """Remove an uploaded file if it safely exists."""
    target = resolve_upload_path(rel_path)
    if target is not None:
        try:
            target.unlink(missing_ok=True)
        except OSError:
            pass
