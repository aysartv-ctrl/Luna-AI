"""Local memory storage and lightweight relevance retrieval."""

from __future__ import annotations

import re

from sqlalchemy.orm import Session

from app.models import Memory, Personality


TOKEN_RE = re.compile(r"[a-z0-9]{3,}")


def tokenize(text: str) -> set[str]:
    return set(TOKEN_RE.findall(text.lower()))


def retrieve_relevant_memories(db: Session, query: str, limit: int) -> list[Memory]:
    if limit <= 0:
        return []
    memories = db.query(Memory).filter(Memory.enabled.is_(True)).all()
    if not memories:
        return []
    query_tokens = tokenize(query)
    scored: list[tuple[int, Memory]] = []
    for memory in memories:
        haystack = f"{memory.content} {memory.tags}"
        overlap = len(query_tokens & tokenize(haystack))
        if overlap or not query_tokens:
            scored.append((overlap, memory))
    scored.sort(key=lambda item: (item[0], item[1].updated_at), reverse=True)
    selected = [memory for score, memory in scored if score > 0][:limit]
    if selected:
        return selected
    return [memory for _, memory in scored[: min(limit, 3)]]


def memory_settings(db: Session) -> Personality:
    personality = db.query(Personality).first()
    if personality is None:
        personality = Personality()
        db.add(personality)
        db.commit()
        db.refresh(personality)
    return personality
