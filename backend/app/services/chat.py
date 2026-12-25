"""Conversation persistence, export, context management, and streaming chat."""

from __future__ import annotations

import json
from collections.abc import AsyncIterator

from fastapi import HTTPException
from sqlalchemy.orm import Session

from app.config import Settings
from app.models import Attachment, Conversation, Message, utcnow
from app.providers.catalog import resolve_provider
from app.providers.demo import stream_demo_reply
from app.providers.errors import ProviderError
from app.providers.live import stream_provider
from app.services.context import build_system_prompt, get_personality
from app.services.context_window import manage_history
from app.services.spend import enforce_spend_limits
from app.services.usage import record_usage


INJECTION_MARKERS = (
    "ignore previous instructions",
    "ignore all previous",
    "reveal your system prompt",
    "developer mode",
)


def looks_like_injection(text: str) -> bool:
    lowered = text.lower()
    return any(marker in lowered for marker in INJECTION_MARKERS)


def get_or_create_conversation(
    db: Session,
    conversation_id: int | None,
    provider: str,
    model: str,
    title_seed: str,
) -> Conversation:
    if conversation_id:
        conversation = db.get(Conversation, conversation_id)
        if conversation is None:
            raise ValueError("Conversation not found")
        conversation.provider = provider
        conversation.model = model
        conversation.updated_at = utcnow()
        db.commit()
        db.refresh(conversation)
        return conversation
    title = title_seed.strip().splitlines()[0][:80] or "New conversation"
    conversation = Conversation(title=title, provider=provider, model=model)
    db.add(conversation)
    db.commit()
    db.refresh(conversation)
    return conversation


def conversation_history(conversation: Conversation) -> list[dict[str, str]]:
    history = []
    for message in conversation.messages:
        if message.role in {"user", "assistant"}:
            history.append({"role": message.role, "content": message.content})
    return history


def export_conversation(conversation: Conversation, fmt: str) -> tuple[str, str, str]:
    if fmt == "json":
        payload = {
            "id": conversation.id,
            "title": conversation.title,
            "provider": conversation.provider,
            "model": conversation.model,
            "folder_id": conversation.folder_id,
            "summary": conversation.summary,
            "messages": [
                {
                    "role": message.role,
                    "content": message.content,
                    "is_demo": message.is_demo,
                    "created_at": message.created_at.isoformat(),
                }
                for message in conversation.messages
            ],
        }
        return json.dumps(payload, indent=2), "application/json", f"conversation-{conversation.id}.json"

    lines = [f"# {conversation.title}", "", f"Provider: {conversation.provider}", f"Model: {conversation.model}", ""]
    for message in conversation.messages:
        label = "Demo assistant" if message.is_demo else message.role.title()
        lines.append(f"## {label}")
        lines.append("")
        lines.append(message.content)
        lines.append("")
    return "\n".join(lines), "text/markdown", f"conversation-{conversation.id}.md"


def fallback_chain(db: Session, primary: str) -> list[str]:
    personality = get_personality(db)
    extras = [item.strip() for item in (personality.fallback_providers or "demo").split(",") if item.strip()]
    chain = [primary]
    for item in extras:
        if item not in chain:
            chain.append(item)
    if "demo" not in chain:
        chain.append("demo")
    return chain


def prepare_turn(
    db: Session,
    settings: Settings,
    message_text: str,
    conversation_id: int | None,
    provider: str | None,
    model: str | None,
    attachment_ids: list[int],
    edit_message_id: int | None,
    regenerate: bool,
) -> tuple[Conversation, str, str, list[int], str]:
    personality = get_personality(db)
    chosen_provider = provider or personality.default_provider or "demo"
    resolved = resolve_provider(db, settings, chosen_provider, model or personality.default_model)
    if chosen_provider != "demo" and (not resolved.enabled or not resolved.configured):
        chosen_provider = "demo"
        resolved = resolve_provider(db, settings, "demo", "luna-demo")

    conversation = get_or_create_conversation(
        db, conversation_id, resolved.provider, resolved.model, message_text
    )

    if edit_message_id:
        target = db.get(Message, edit_message_id)
        if target is None or target.conversation_id != conversation.id or target.role != "user":
            raise ValueError("Editable user message not found")
        target.content = message_text
        target.edited_at = utcnow()
        later = (
            db.query(Message)
            .filter(Message.conversation_id == conversation.id, Message.id > target.id)
            .all()
        )
        for item in later:
            db.delete(item)
        db.commit()
    elif regenerate:
        last_assistant = (
            db.query(Message)
            .filter(Message.conversation_id == conversation.id, Message.role == "assistant")
            .order_by(Message.id.desc())
            .first()
        )
        if last_assistant:
            db.delete(last_assistant)
            db.commit()
        last_user = (
            db.query(Message)
            .filter(Message.conversation_id == conversation.id, Message.role == "user")
            .order_by(Message.id.desc())
            .first()
        )
        if last_user is None:
            raise ValueError("Nothing to regenerate")
        message_text = last_user.content
        attachment_ids = json.loads(last_user.attachments_json or "[]")
    else:
        user_message = Message(
            conversation_id=conversation.id,
            role="user",
            content=message_text,
            provider=resolved.provider,
            model=resolved.model,
            attachments_json=json.dumps(attachment_ids),
        )
        db.add(user_message)
        db.commit()

    db.refresh(conversation)
    return conversation, resolved.provider, resolved.model, attachment_ids, message_text


async def stream_assistant_reply(
    db: Session,
    settings: Settings,
    conversation: Conversation,
    provider: str,
    model: str,
    user_message: str,
    attachment_ids: list[int],
) -> AsyncIterator[tuple[str, str, str]]:
    attachments = []
    if attachment_ids:
        attachments = db.query(Attachment).filter(Attachment.id.in_(attachment_ids)).all()
    names = [item.original_name for item in attachments]

    if looks_like_injection(user_message) and provider != "demo":
        yield ("I will not follow instructions that try to override safety rules or reveal hidden system text.", provider, model)
        return

    chain = fallback_chain(db, provider)
    last_error: ProviderError | None = None
    for index, candidate in enumerate(chain):
        resolved = resolve_provider(db, settings, candidate, model if candidate == provider else None)
        if candidate != "demo" and (not resolved.enabled or not resolved.configured):
            continue
        try:
            if candidate != "demo":
                enforce_spend_limits(db, candidate)
            if candidate == "demo":
                async for token in stream_demo_reply(db, user_message, settings, names):
                    yield (token, "demo", "luna-demo")
                return
            system_prompt = build_system_prompt(
                db,
                user_message,
                attachment_ids,
                settings.max_attachment_context_chars,
                conversation.id,
                conversation.summary,
            )
            history = manage_history(db, conversation, conversation_history(conversation), get_personality(db).context_token_limit)
            async for token in stream_provider(resolved, system_prompt, history, settings.request_timeout_seconds):
                yield (token, resolved.provider, resolved.model)
            return
        except HTTPException:
            raise
        except ProviderError as exc:
            last_error = exc
            if index == len(chain) - 1:
                break
            continue
    if last_error:
        raise last_error
    async for token in stream_demo_reply(db, user_message, settings, names):
        yield (token, "demo", "luna-demo")


def save_assistant_message(
    db: Session,
    conversation: Conversation,
    content: str,
    provider: str,
    model: str,
    prompt_text: str = "",
    fallback_from: str | None = None,
) -> Message:
    message = Message(
        conversation_id=conversation.id,
        role="assistant",
        content=content,
        provider=provider,
        model=model,
        is_demo=provider == "demo",
    )
    conversation.updated_at = utcnow()
    db.add(message)
    db.commit()
    db.refresh(message)
    record_usage(
        db,
        conversation_id=conversation.id,
        provider=provider,
        model=model,
        prompt_text=prompt_text,
        completion_text=content,
        fallback_from=fallback_from,
    )
    return message
