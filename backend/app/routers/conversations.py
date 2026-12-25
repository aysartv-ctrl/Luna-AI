from fastapi import APIRouter, Depends, HTTPException, Query
from fastapi.responses import Response
from sqlalchemy import or_
from sqlalchemy.orm import Session, joinedload

from app.auth import require_auth
from app.database import get_db
from app.models import Conversation, ConversationFolder, Message, utcnow
from app.schemas import ConversationCreate, ConversationOut, ConversationSummary, ConversationUpdate, MessageEdit, MessageOut
from app.security import sanitize_text
from app.services.chat import export_conversation


router = APIRouter(prefix="/api/conversations", tags=["conversations"], dependencies=[Depends(require_auth)])


@router.get("/folders")
def list_folders(db: Session = Depends(get_db)) -> list[dict]:
    return [{"id": item.id, "name": item.name} for item in db.query(ConversationFolder).order_by(ConversationFolder.name).all()]


@router.post("/folders")
def create_folder(payload: dict, db: Session = Depends(get_db)) -> dict:
    name = str(payload.get("name") or "").strip()
    if not name:
        raise HTTPException(status_code=400, detail="Folder name is required")
    folder = ConversationFolder(name=name[:120])
    db.add(folder)
    db.commit()
    db.refresh(folder)
    return {"id": folder.id, "name": folder.name}


@router.delete("/folders/{folder_id}")
def delete_folder(folder_id: int, db: Session = Depends(get_db)) -> dict[str, bool]:
    folder = db.get(ConversationFolder, folder_id)
    if folder is None:
        raise HTTPException(status_code=404, detail="Folder not found")
    db.query(Conversation).filter(Conversation.folder_id == folder_id).update({"folder_id": None})
    db.delete(folder)
    db.commit()
    return {"ok": True}


@router.get("", response_model=list[ConversationSummary])
def list_conversations(
    q: str | None = Query(default=None, max_length=200),
    folder_id: int | None = Query(default=None),
    db: Session = Depends(get_db),
) -> list[Conversation]:
    query = db.query(Conversation)
    if folder_id is not None:
        query = query.filter(Conversation.folder_id == folder_id)
    if q:
        like = f"%{q}%"
        query = query.outerjoin(Message).filter(
            or_(Conversation.title.ilike(like), Message.content.ilike(like))
        ).distinct()
    return query.order_by(Conversation.updated_at.desc()).all()


@router.post("", response_model=ConversationOut)
def create_conversation(payload: ConversationCreate, db: Session = Depends(get_db)) -> Conversation:
    conversation = Conversation(
        title=payload.title[:200], provider=payload.provider, model=payload.model, folder_id=payload.folder_id
    )
    db.add(conversation)
    db.commit()
    db.refresh(conversation)
    return conversation


@router.get("/{conversation_id}", response_model=ConversationOut)
def get_conversation(conversation_id: int, db: Session = Depends(get_db)) -> Conversation:
    conversation = (
        db.query(Conversation)
        .options(joinedload(Conversation.messages))
        .filter(Conversation.id == conversation_id)
        .first()
    )
    if conversation is None:
        raise HTTPException(status_code=404, detail="Conversation not found")
    return conversation


@router.patch("/{conversation_id}", response_model=ConversationOut)
def update_conversation(
    conversation_id: int, payload: ConversationUpdate, db: Session = Depends(get_db)
) -> Conversation:
    conversation = db.get(Conversation, conversation_id)
    if conversation is None:
        raise HTTPException(status_code=404, detail="Conversation not found")
    if payload.title is not None:
        conversation.title = sanitize_text(payload.title, 200)
    if payload.provider is not None:
        conversation.provider = payload.provider
    if payload.model is not None:
        conversation.model = payload.model
    if payload.folder_id is not None:
        conversation.folder_id = payload.folder_id
    conversation.updated_at = utcnow()
    db.commit()
    db.refresh(conversation)
    return conversation


@router.delete("/{conversation_id}")
def delete_conversation(conversation_id: int, db: Session = Depends(get_db)) -> dict[str, bool]:
    conversation = db.get(Conversation, conversation_id)
    if conversation is None:
        raise HTTPException(status_code=404, detail="Conversation not found")
    db.delete(conversation)
    db.commit()
    return {"ok": True}


@router.get("/{conversation_id}/export")
def export(conversation_id: int, format: str = Query(default="markdown"), db: Session = Depends(get_db)) -> Response:
    conversation = (
        db.query(Conversation)
        .options(joinedload(Conversation.messages))
        .filter(Conversation.id == conversation_id)
        .first()
    )
    if conversation is None:
        raise HTTPException(status_code=404, detail="Conversation not found")
    if format not in {"markdown", "json"}:
        raise HTTPException(status_code=400, detail="format must be markdown or json")
    body, media_type, filename = export_conversation(conversation, format)
    return Response(
        content=body,
        media_type=media_type,
        headers={"Content-Disposition": f'attachment; filename="{filename}"'},
    )


@router.patch("/{conversation_id}/messages/{message_id}", response_model=MessageOut)
def edit_message(
    conversation_id: int, message_id: int, payload: MessageEdit, db: Session = Depends(get_db)
) -> Message:
    message = db.get(Message, message_id)
    if message is None or message.conversation_id != conversation_id:
        raise HTTPException(status_code=404, detail="Message not found")
    message.content = sanitize_text(payload.content, 32000)
    message.edited_at = utcnow()
    db.commit()
    db.refresh(message)
    return message
