from fastapi import APIRouter, Depends, File, Form, UploadFile
from fastapi.responses import Response
from sqlalchemy.orm import Session

from app.auth import require_auth
from app.database import get_db
from app.services.backup import decrypt_backup, encrypt_backup, restore_backup_archive


router = APIRouter(prefix="/api/backup", tags=["backup"], dependencies=[Depends(require_auth)])


@router.post("/export")
def export_backup(passphrase: str = Form(...), db: Session = Depends(get_db)) -> Response:
    db.commit()
    blob = encrypt_backup(passphrase)
    return Response(
        content=blob,
        media_type="application/octet-stream",
        headers={"Content-Disposition": 'attachment; filename="luna-backup.luna"'},
    )


@router.post("/restore")
async def restore_backup(passphrase: str = Form(...), file: UploadFile = File(...)) -> dict:
    blob = await file.read()
    archive = decrypt_backup(passphrase, blob)
    return restore_backup_archive(archive)
