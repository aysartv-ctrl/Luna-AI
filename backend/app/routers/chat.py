import json

from fastapi import APIRouter, Depends, HTTPException
from fastapi.responses import StreamingResponse
from sqlalchemy.orm import Session, joinedload

from app.auth import require_auth
from app.config import Settings, get_settings
from app.database import SessionLocal, get_db
from app.models import Conversation
from app.providers.errors import ProviderError
from app.schemas import ChatRequest
from app.security import sanitize_text
from app.services.chat import prepare_turn, save_assistant_message, stream_assistant_reply
from app.services.spend import enforce_spend_limits


router = APIRouter(prefix="/api/chat", tags=["chat"], dependencies=[Depends(require_auth)])


def _sse(event: str, data: dict) -> str:
    return f"event: {event}\ndata: {json.dumps(data)}\n\n"


@router.post("/stream")
async def stream_chat(
    payload: ChatRequest,
    db: Session = Depends(get_db),
    settings: Settings = Depends(get_settings),
) -> StreamingResponse:
    try:
        message_text = sanitize_text(payload.message if not payload.regenerate else (payload.message or "regenerate"), settings.max_message_chars)
    except HTTPException:
        if payload.regenerate:
            message_text = "regenerate"
        else:
            raise

    try:
        conversation, provider, model, attachment_ids, message_text = prepare_turn(
            db=db,
            settings=settings,
            message_text=message_text,
            conversation_id=payload.conversation_id,
            provider=payload.provider,
            model=payload.model,
            attachment_ids=payload.attachment_ids,
            edit_message_id=payload.edit_message_id,
            regenerate=payload.regenerate,
        )
    except ValueError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc

    if provider != "demo":
        enforce_spend_limits(db, provider)

    conversation_id = conversation.id

    async def event_stream():
        yield _sse(
            "meta",
            {
                "conversation_id": conversation_id,
                "provider": provider,
                "model": model,
                "demo": provider == "demo",
                "mode": "demo" if provider == "demo" else "live",
                "notice": (
                    "Demo Mode: simulated local response, not a real AI model."
                    if provider == "demo"
                    else None
                ),
            },
        )
        collected: list[str] = []
        used_provider = provider
        used_model = model
        stream_db = SessionLocal()
        try:
            live_conversation = (
                stream_db.query(Conversation)
                .options(joinedload(Conversation.messages))
                .filter(Conversation.id == conversation_id)
                .first()
            )
            if live_conversation is None:
                yield _sse("error", {"detail": "Conversation not found"})
                return
            async for token, used_provider, used_model in stream_assistant_reply(
                stream_db, settings, live_conversation, provider, model, message_text, attachment_ids
            ):
                collected.append(token)
                yield _sse("token", {"text": token})
            fallback_from = provider if used_provider != provider else None
            saved = save_assistant_message(
                stream_db,
                live_conversation,
                "".join(collected),
                used_provider,
                used_model,
                prompt_text=message_text,
                fallback_from=fallback_from,
            )
            if fallback_from:
                yield _sse(
                    "fallback",
                    {"from": fallback_from, "to": used_provider, "model": used_model},
                )
            yield _sse(
                "done",
                {
                    "message_id": saved.id,
                    "conversation_id": conversation_id,
                    "demo": used_provider == "demo",
                    "mode": "demo" if used_provider == "demo" else "live",
                    "provider": used_provider,
                    "model": used_model,
                },
            )
        except HTTPException as exc:
            yield _sse("error", {"detail": str(exc.detail), "kind": "spend_limit"})
        except ProviderError as exc:
            yield _sse("error", {"detail": str(exc), "kind": getattr(exc, "kind", "unknown")})
        except Exception:
            yield _sse("error", {"detail": "The assistant could not complete this response."})
        finally:
            stream_db.close()

    return StreamingResponse(event_stream(), media_type="text/event-stream")
