"""Build system prompts from personality, memories, and local workspace state."""

from __future__ import annotations

from sqlalchemy.orm import Session

from app.models import Attachment, Memory, Personality
from app.security import TEXT_EXTENSIONS
from app.services.memory import retrieve_relevant_memories


def get_personality(db: Session) -> Personality:
    personality = db.query(Personality).first()
    if personality is None:
        personality = Personality()
        db.add(personality)
        db.commit()
        db.refresh(personality)
    return personality


def attachment_context(db: Session, attachment_ids: list[int], max_chars: int) -> str:
    if not attachment_ids:
        return ""
    rows = db.query(Attachment).filter(Attachment.id.in_(attachment_ids)).all()
    chunks: list[str] = []
    remaining = max_chars
    for row in rows:
        header = f"Attachment: {row.original_name} ({row.content_type}, {row.size_bytes} bytes)"
        body = row.text_excerpt or "[binary or non-text file; contents were not inlined]"
        piece = f"{header}\n{body}"
        if len(piece) > remaining:
            piece = piece[:remaining]
        chunks.append(piece)
        remaining -= len(piece)
        if remaining <= 0:
            break
    return "\n\n".join(chunks)


def build_system_prompt(db: Session, user_message: str, attachment_ids: list[int], max_attachment_chars: int) -> str:
    personality = get_personality(db)
    parts = [
        f"You are {personality.assistant_name}, a local-first AI assistant.",
        f"Communication style: {personality.communication_style}.",
        f"Personality: {personality.personality}.",
        f"Preferred language: {personality.preferred_language}.",
        f"Response length: {personality.response_length}.",
        personality.system_instructions.strip(),
        "Never claim to have performed an action unless a tool result confirms it.",
        "Do not request or repeat secrets.",
        "Slash commands the user may use: /remember, /todo, /note, /income, /expense, /summary, /agent, /help.",
    ]
    if personality.memory_enabled:
        memories = retrieve_relevant_memories(db, user_message, personality.memory_max_inject)
        if memories:
            rendered = "\n".join(f"- {item.content}" for item in memories)
            parts.append("Relevant saved memories:\n" + rendered)
    files = attachment_context(db, attachment_ids, max_attachment_chars)
    if files:
        parts.append("Attached file context:\n" + files)
    return "\n".join(part for part in parts if part)


def is_text_attachment(extension: str) -> bool:
    return extension in TEXT_EXTENSIONS
