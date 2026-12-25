"""Passphrase-protected encrypted backup export and restore."""

from __future__ import annotations

import io
import json
import os
import zipfile
from pathlib import Path

from cryptography.hazmat.primitives.ciphers.aead import AESGCM
from cryptography.hazmat.primitives.kdf.pbkdf2 import PBKDF2HMAC
from cryptography.hazmat.primitives import hashes
from fastapi import HTTPException

from app.config import get_settings


MAGIC = b"LUNABAK1"
KDF_ITERATIONS = 600_000
SALT_LEN = 16
NONCE_LEN = 12


def _derive_key(passphrase: str, salt: bytes) -> bytes:
    if not passphrase or len(passphrase) < 8:
        raise HTTPException(status_code=400, detail="Backup passphrase must be at least 8 characters")
    kdf = PBKDF2HMAC(algorithm=hashes.SHA256(), length=32, salt=salt, iterations=KDF_ITERATIONS)
    return kdf.derive(passphrase.encode("utf-8"))


def _sqlite_path() -> Path:
    settings = get_settings()
    url = settings.database_url
    if url.startswith("sqlite:///"):
        return Path(url.replace("sqlite:///", "", 1))
    raise HTTPException(status_code=400, detail="Encrypted backups currently support SQLite only")


def build_backup_archive() -> bytes:
    settings = get_settings()
    buffer = io.BytesIO()
    db_path = _sqlite_path()
    with zipfile.ZipFile(buffer, "w", compression=zipfile.ZIP_DEFLATED) as archive:
        if db_path.exists():
            archive.write(db_path, arcname="luna.db")
        wal = Path(str(db_path) + "-wal")
        shm = Path(str(db_path) + "-shm")
        if wal.exists():
            archive.write(wal, arcname="luna.db-wal")
        if shm.exists():
            archive.write(shm, arcname="luna.db-shm")
        uploads = Path(settings.upload_dir)
        if uploads.exists():
            for path in uploads.rglob("*"):
                if path.is_file():
                    archive.write(path, arcname=f"uploads/{path.relative_to(uploads).as_posix()}")
        key_file = Path(settings.data_dir) / ".luna_encryption_key"
        if key_file.exists():
            archive.write(key_file, arcname=".luna_encryption_key")
        archive.writestr("manifest.json", json.dumps({"app": "Luna AI", "format": "luna-backup-v1"}))
    return buffer.getvalue()


def encrypt_backup(passphrase: str, plaintext: bytes | None = None) -> bytes:
    payload = plaintext if plaintext is not None else build_backup_archive()
    salt = os.urandom(SALT_LEN)
    nonce = os.urandom(NONCE_LEN)
    key = _derive_key(passphrase, salt)
    ciphertext = AESGCM(key).encrypt(nonce, payload, MAGIC)
    return MAGIC + salt + nonce + ciphertext


def decrypt_backup(passphrase: str, blob: bytes) -> bytes:
    if not blob.startswith(MAGIC) or len(blob) < len(MAGIC) + SALT_LEN + NONCE_LEN + 16:
        raise HTTPException(status_code=400, detail="File is not a Luna AI encrypted backup")
    offset = len(MAGIC)
    salt = blob[offset : offset + SALT_LEN]
    nonce = blob[offset + SALT_LEN : offset + SALT_LEN + NONCE_LEN]
    ciphertext = blob[offset + SALT_LEN + NONCE_LEN :]
    key = _derive_key(passphrase, salt)
    try:
        return AESGCM(key).decrypt(nonce, ciphertext, MAGIC)
    except Exception as exc:  # noqa: BLE001
        raise HTTPException(status_code=400, detail="Wrong passphrase or corrupted backup") from exc


def restore_backup_archive(archive_bytes: bytes) -> dict[str, int]:
    settings = get_settings()
    restored = 0
    with zipfile.ZipFile(io.BytesIO(archive_bytes), "r") as archive:
        names = archive.namelist()
        if "luna.db" not in names:
            raise HTTPException(status_code=400, detail="Backup archive is missing luna.db")
        db_path = _sqlite_path()
        db_path.parent.mkdir(parents=True, exist_ok=True)
        db_path.write_bytes(archive.read("luna.db"))
        restored += 1
        for suffix in ("-wal", "-shm"):
            name = f"luna.db{suffix}"
            target = Path(str(db_path) + suffix)
            if name in names:
                target.write_bytes(archive.read(name))
            elif target.exists():
                target.unlink()
        uploads = Path(settings.upload_dir)
        uploads.mkdir(parents=True, exist_ok=True)
        for name in names:
            if name.startswith("uploads/") and not name.endswith("/"):
                relative = name[len("uploads/") :]
                if ".." in Path(relative).parts:
                    continue
                dest = uploads / relative
                dest.parent.mkdir(parents=True, exist_ok=True)
                dest.write_bytes(archive.read(name))
                restored += 1
        if ".luna_encryption_key" in names:
            key_path = Path(settings.data_dir) / ".luna_encryption_key"
            key_path.write_bytes(archive.read(".luna_encryption_key"))
            os.chmod(key_path, 0o600)
            restored += 1
    return {"restored_files": restored}
