import uuid
from pathlib import Path

from fastapi import APIRouter, Depends, File, HTTPException, UploadFile
from sqlalchemy.orm import Session

from app.auth import require_auth
from app.config import Settings, get_settings
from app.database import get_db
from app.models import Attachment
from app.schemas import AttachmentOut
from app.security import TEXT_EXTENSIONS, read_and_validate_upload


router = APIRouter(prefix="/api/files", tags=["files"], dependencies=[Depends(require_auth)])


@router.post("", response_model=AttachmentOut)
async def upload_file(
    file: UploadFile = File(...),
    db: Session = Depends(get_db),
    settings: Settings = Depends(get_settings),
) -> Attachment:
    safe_name, content, extension = await read_and_validate_upload(file, settings.max_upload_bytes)
    stored_name = f"{uuid.uuid4().hex}{extension}"
    destination = Path(settings.upload_dir) / stored_name
    destination.write_bytes(content)

    excerpt = None
    if extension in TEXT_EXTENSIONS:
        excerpt = content.decode("utf-8", errors="replace")[: settings.max_attachment_context_chars]

    attachment = Attachment(
        original_name=safe_name,
        stored_name=stored_name,
        content_type=file.content_type or "application/octet-stream",
        size_bytes=len(content),
        extension=extension,
        text_excerpt=excerpt,
    )
    db.add(attachment)
    db.commit()
    db.refresh(attachment)
    return attachment


@router.get("", response_model=list[AttachmentOut])
def list_files(db: Session = Depends(get_db)) -> list[Attachment]:
    return db.query(Attachment).order_by(Attachment.id.desc()).all()


@router.delete("/{attachment_id}")
def delete_file(
    attachment_id: int,
    db: Session = Depends(get_db),
    settings: Settings = Depends(get_settings),
) -> dict[str, bool]:
    attachment = db.get(Attachment, attachment_id)
    if attachment is None:
        raise HTTPException(status_code=404, detail="Attachment not found")
    path = Path(settings.upload_dir) / attachment.stored_name
    if path.exists():
        path.unlink()
    db.delete(attachment)
    db.commit()
    return {"ok": True}


@router.get("/{attachment_id}", response_model=AttachmentOut)
def get_attachment(attachment_id: int, db: Session = Depends(get_db)) -> Attachment:
    attachment = db.get(Attachment, attachment_id)
    if attachment is None:
        raise HTTPException(status_code=404, detail="Attachment not found")
    return attachment
