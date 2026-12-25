"""Context window trimming and extractive conversation summarization."""

from __future__ import annotations

from sqlalchemy.orm import Session

from app.models import Conversation, Message, utcnow
from app.services.usage import estimate_tokens


def summarize_messages(messages: list[Message], max_chars: int = 1200) -> str:
    if not messages:
        return ""
    lines = []
    for message in messages:
        snippet = " ".join(message.content.split())
        if len(snippet) > 180:
            snippet = snippet[:177] + "..."
        lines.append(f"{message.role}: {snippet}")
    summary = " | ".join(lines)
    return summary[:max_chars]


def manage_history(
    db: Session,
    conversation: Conversation,
    history: list[dict[str, str]],
    token_limit: int,
) -> list[dict[str, str]]:
    total = sum(estimate_tokens(item["content"]) for item in history)
    if total <= token_limit:
        return history

    keep = 6
    older = conversation.messages[:-keep] if len(conversation.messages) > keep else []
    recent = history[-keep:] if len(history) > keep else history
    summary = summarize_messages(older)
    conversation.summary = summary
    conversation.summary_tokens = estimate_tokens(summary)
    conversation.updated_at = utcnow()
    db.commit()
    if summary:
        return [{"role": "system", "content": f"Earlier conversation summary: {summary}"}, *recent]
    return recent
