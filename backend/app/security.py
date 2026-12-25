"""Input validation, filename sanitization, and upload checks."""

from __future__ import annotations

import re
from pathlib import Path

from fastapi import HTTPException, UploadFile, status


ALLOWED_EXTENSIONS = {
    ".txt",
    ".md",
    ".csv",
    ".json",
    ".pdf",
    ".png",
    ".jpg",
    ".jpeg",
    ".gif",
    ".webp",
}

ALLOWED_MIME_TYPES = {
    "text/plain",
    "text/markdown",
    "text/csv",
    "application/json",
    "application/pdf",
    "image/png",
    "image/jpeg",
    "image/gif",
    "image/webp",
    "application/octet-stream",
}

TEXT_EXTENSIONS = {".txt", ".md", ".csv", ".json"}

MAGIC_BYTES = {
    ".png": [b"\x89PNG\r\n\x1a\n"],
    ".jpg": [b"\xff\xd8\xff"],
    ".jpeg": [b"\xff\xd8\xff"],
    ".gif": [b"GIF87a", b"GIF89a"],
    ".webp": [b"RIFF"],
    ".pdf": [b"%PDF"],
}

SAFE_NAME_RE = re.compile(r"[^A-Za-z0-9._-]+")
CONTROL_CHARS_RE = re.compile(r"[\x00-\x08\x0b\x0c\x0e-\x1f]")


def sanitize_text(value: str, max_chars: int) -> str:
    cleaned = CONTROL_CHARS_RE.sub("", value).strip()
    if not cleaned:
        raise HTTPException(status_code=status.HTTP_422_UNPROCESSABLE_ENTITY, detail="Text cannot be empty")
    if len(cleaned) > max_chars:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail=f"Text exceeds {max_chars} characters",
        )
    return cleaned


def sanitize_filename(filename: str | None) -> str:
    raw = Path(filename or "upload").name
    cleaned = SAFE_NAME_RE.sub("_", raw).strip("._")
    if not cleaned:
        cleaned = "upload"
    return cleaned[:120]


def extension_of(filename: str) -> str:
    return Path(filename).suffix.lower()


def validate_upload_metadata(filename: str, content_type: str | None, size: int, max_bytes: int) -> str:
    safe_name = sanitize_filename(filename)
    ext = extension_of(safe_name)
    if ext not in ALLOWED_EXTENSIONS:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"File type '{ext or 'unknown'}' is not allowed",
        )
    if content_type and content_type not in ALLOWED_MIME_TYPES:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"MIME type '{content_type}' is not allowed",
        )
    if size <= 0:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Empty files are not allowed")
    if size > max_bytes:
        raise HTTPException(
            status_code=status.HTTP_413_REQUEST_ENTITY_TOO_LARGE,
            detail=f"File exceeds the {max_bytes} byte limit",
        )
    return safe_name


def validate_magic_bytes(ext: str, content: bytes) -> None:
    expected = MAGIC_BYTES.get(ext)
    if not expected:
        return
    if not any(content.startswith(magic) for magic in expected):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="File content does not match the declared type",
        )
    if ext == ".webp" and b"WEBP" not in content[:16]:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="File content does not match the declared type",
        )


async def read_and_validate_upload(upload: UploadFile, max_bytes: int) -> tuple[str, bytes, str]:
    filename = upload.filename or "upload"
    content = await upload.read(max_bytes + 1)
    safe_name = validate_upload_metadata(filename, upload.content_type, len(content), max_bytes)
    validate_magic_bytes(extension_of(safe_name), content)
    return safe_name, content, extension_of(safe_name)


def mask_secret(value: str | None) -> str | None:
    if not value:
        return None
    if len(value) <= 4:
        return "****"
    return f"{'*' * max(4, len(value) - 4)}{value[-4:]}"
