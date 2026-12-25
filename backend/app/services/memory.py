"""Short-term and long-term memory with CPU-friendly semantic search."""

from __future__ import annotations

import hashlib
import math
import re
from collections import Counter
from datetime import datetime, timedelta, timezone

from sqlalchemy.orm import Session

from app.models import Conversation, Memory, Message, Personality, utcnow


TOKEN_RE = re.compile(r"[^\W_]{2,}", re.UNICODE)
CATEGORY_HINTS = {
    "preference": ("prefer", "like", "dislike", "favorite"),
    "business": ("invoice", "customer", "inventory", "sale", "expense", "debt"),
    "schedule": ("tomorrow", "monday", "meeting", "remind", "deadline"),
    "personal": ("name", "birthday", "family", "home"),
    "work": ("project", "task", "todo", "client"),
}


def tokenize(text: str) -> list[str]:
    return TOKEN_RE.findall(text.lower())


def fingerprint_for(content: str) -> str:
    normalized = " ".join(tokenize(content))
    return hashlib.sha256(normalized.encode("utf-8")).hexdigest()


def categorize_memory(content: str, tags: str = "") -> str:
    haystack = f"{content} {tags}".lower()
    for category, hints in CATEGORY_HINTS.items():
        if any(hint in haystack for hint in hints):
            return category
    return "general"


def _tfidf_vectors(documents: list[list[str]]) -> list[dict[str, float]]:
    df: Counter[str] = Counter()
    for doc in documents:
        df.update(set(doc))
    n_docs = max(len(documents), 1)
    vectors = []
    for doc in documents:
        tf = Counter(doc)
        length = max(len(doc), 1)
        vector = {
            term: (count / length) * math.log((1 + n_docs) / (1 + df[term])) + 1e-9
            for term, count in tf.items()
        }
        vectors.append(vector)
    return vectors


def _cosine(left: dict[str, float], right: dict[str, float]) -> float:
    if not left or not right:
        return 0.0
    dot = sum(value * right.get(term, 0.0) for term, value in left.items())
    left_norm = math.sqrt(sum(value * value for value in left.values()))
    right_norm = math.sqrt(sum(value * value for value in right.values()))
    if left_norm == 0 or right_norm == 0:
        return 0.0
    return dot / (left_norm * right_norm)


def _tf_vector(tokens: list[str]) -> dict[str, float]:
    counts: dict[str, float] = {}
    for token in tokens:
        counts[token] = counts.get(token, 0.0) + 1.0
    return counts


def semantic_search(memories: list[Memory], query: str, limit: int) -> list[tuple[float, Memory]]:
    if not memories or limit <= 0:
        return []
    query_tokens = tokenize(query)
    query_set = set(query_tokens)
    scored: list[tuple[float, Memory]] = []
    for memory in memories:
        doc_tokens = tokenize(f"{memory.content} {memory.tags} {memory.category}")
        overlap = len(query_set & set(doc_tokens))
        cosine = _cosine(_tf_vector(doc_tokens), _tf_vector(query_tokens))
        score = overlap + cosine
        scored.append((score, memory))
    scored.sort(key=lambda item: (item[0], item[1].updated_at), reverse=True)
    return scored[:limit]


def retrieve_relevant_memories(db: Session, query: str, limit: int, fallback: bool = True) -> list[Memory]:
    apply_retention(db)
    if limit <= 0:
        return []
    memories = db.query(Memory).filter(Memory.enabled.is_(True)).all()
    if not memories:
        return []
    scored = semantic_search(memories, query, limit)
    selected = [memory for score, memory in scored if score > 0][:limit]
    if selected:
        return selected
    if fallback and not query.strip():
        return [memory for _, memory in scored[: min(limit, 3)]]
    return []


def find_duplicate(db: Session, content: str) -> Memory | None:
    fingerprint = fingerprint_for(content)
    exact = db.query(Memory).filter(Memory.fingerprint == fingerprint).first()
    if exact:
        return exact
    memories = db.query(Memory).all()
    scored = semantic_search(memories, content, 1)
    if scored and scored[0][0] >= 1.92:
        return scored[0][1]
    return None


def short_term_context(db: Session, conversation_id: int | None, limit: int = 8) -> list[str]:
    if not conversation_id:
        return []
    rows = (
        db.query(Message)
        .filter(Message.conversation_id == conversation_id)
        .order_by(Message.id.desc())
        .limit(limit)
        .all()
    )
    return [f"{row.role}: {row.content[:240]}" for row in reversed(rows)]


def apply_retention(db: Session) -> int:
    personality = db.query(Personality).first()
    days = personality.memory_retention_days if personality else 0
    if not days or days <= 0:
        return 0
    cutoff = datetime.now(timezone.utc) - timedelta(days=days)
    stale = db.query(Memory).filter(Memory.updated_at < cutoff).all()
    for memory in stale:
        db.delete(memory)
    if stale:
        db.commit()
    return len(stale)


def memory_settings(db: Session) -> Personality:
    personality = db.query(Personality).first()
    if personality is None:
        personality = Personality()
        db.add(personality)
        db.commit()
        db.refresh(personality)
    return personality


def export_memories(db: Session) -> list[dict]:
    return [
        {
            "content": item.content,
            "tags": item.tags,
            "source": item.source,
            "category": item.category,
            "enabled": item.enabled,
        }
        for item in db.query(Memory).order_by(Memory.id.asc()).all()
    ]


def import_memories(db: Session, items: list[dict]) -> dict[str, int]:
    created = 0
    skipped = 0
    for item in items:
        content = str(item.get("content") or "").strip()
        if not content:
            skipped += 1
            continue
        if find_duplicate(db, content):
            skipped += 1
            continue
        db.add(
            Memory(
                content=content,
                tags=str(item.get("tags") or "")[:300],
                source=str(item.get("source") or "import")[:50],
                category=str(item.get("category") or categorize_memory(content, str(item.get("tags") or ""))),
                fingerprint=fingerprint_for(content),
                enabled=bool(item.get("enabled", True)),
            )
        )
        created += 1
    db.commit()
    return {"created": created, "skipped": skipped}


def conversation_summary_text(conversation: Conversation) -> str:
    return conversation.summary or ""
