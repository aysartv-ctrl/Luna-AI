"""Authenticated encryption for secrets stored in SQLite."""

from __future__ import annotations

import os
from pathlib import Path

from cryptography.fernet import Fernet, InvalidToken

from app.config import get_settings


PREFIX = "enc:v1:"


def _key_path() -> Path:
    settings = get_settings()
    return Path(settings.data_dir) / ".luna_encryption_key"


def load_or_create_key() -> bytes:
    settings = get_settings()
    if settings.luna_encryption_key:
        raw = settings.luna_encryption_key.strip().encode("utf-8")
        try:
            Fernet(raw)
            return raw
        except Exception:
            # Derive a Fernet key from an arbitrary passphrase-like env value.
            import base64
            import hashlib

            digest = hashlib.sha256(raw).digest()
            return base64.urlsafe_b64encode(digest)

    path = _key_path()
    if path.exists():
        return path.read_bytes().strip()

    key = Fernet.generate_key()
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes(key)
    os.chmod(path, 0o600)
    return key


def encrypt_secret(value: str | None) -> str | None:
    if not value:
        return None
    if value.startswith(PREFIX):
        return value
    token = Fernet(load_or_create_key()).encrypt(value.encode("utf-8")).decode("utf-8")
    return f"{PREFIX}{token}"


def decrypt_secret(value: str | None) -> str | None:
    if not value:
        return None
    if not value.startswith(PREFIX):
        return value
    token = value[len(PREFIX) :].encode("utf-8")
    try:
        return Fernet(load_or_create_key()).decrypt(token).decode("utf-8")
    except InvalidToken as exc:
        raise RuntimeError("Unable to decrypt a stored secret with the current encryption key") from exc


def is_encrypted(value: str | None) -> bool:
    return bool(value and value.startswith(PREFIX))
