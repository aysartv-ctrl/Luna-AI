from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from app.auth import require_auth
from app.database import get_db
from app.models import Memory, utcnow
from app.schemas import MemoryCreate, MemoryOut, MemoryUpdate
from app.security import sanitize_text
from app.services.memory import retrieve_relevant_memories


router = APIRouter(prefix="/api/memories", tags=["memory"], dependencies=[Depends(require_auth)])


@router.get("", response_model=list[MemoryOut])
def list_memories(db: Session = Depends(get_db)) -> list[Memory]:
    return db.query(Memory).order_by(Memory.updated_at.desc()).all()


@router.get("/search", response_model=list[MemoryOut])
def search_memories(q: str, db: Session = Depends(get_db)) -> list[Memory]:
    return retrieve_relevant_memories(db, q, 20)


@router.post("", response_model=MemoryOut)
def create_memory(payload: MemoryCreate, db: Session = Depends(get_db)) -> Memory:
    memory = Memory(
        content=sanitize_text(payload.content, 4000),
        tags=payload.tags[:300],
        source=payload.source[:50],
        enabled=payload.enabled,
    )
    db.add(memory)
    db.commit()
    db.refresh(memory)
    return memory


@router.patch("/{memory_id}", response_model=MemoryOut)
def update_memory(memory_id: int, payload: MemoryUpdate, db: Session = Depends(get_db)) -> Memory:
    memory = db.get(Memory, memory_id)
    if memory is None:
        raise HTTPException(status_code=404, detail="Memory not found")
    if payload.content is not None:
        memory.content = sanitize_text(payload.content, 4000)
    if payload.tags is not None:
        memory.tags = payload.tags[:300]
    if payload.enabled is not None:
        memory.enabled = payload.enabled
    memory.updated_at = utcnow()
    db.commit()
    db.refresh(memory)
    return memory


@router.delete("/{memory_id}")
def delete_memory(memory_id: int, db: Session = Depends(get_db)) -> dict[str, bool]:
    memory = db.get(Memory, memory_id)
    if memory is None:
        raise HTTPException(status_code=404, detail="Memory not found")
    db.delete(memory)
    db.commit()
    return {"ok": True}
