"""Token estimates and persisted usage/cost tracking."""

from __future__ import annotations

from sqlalchemy.orm import Session

from app.models import UsageRecord


COST_PER_1K = {
    "gpt-4o-mini": (0.00015, 0.0006),
    "gpt-4o": (0.0025, 0.01),
    "gpt-4.1-mini": (0.0004, 0.0016),
    "gpt-4.1": (0.002, 0.008),
    "claude-3-5-haiku-latest": (0.0008, 0.004),
    "claude-3-5-sonnet-latest": (0.003, 0.015),
    "claude-3-7-sonnet-latest": (0.003, 0.015),
    "gemini-2.0-flash": (0.0001, 0.0004),
    "gemini-1.5-flash": (0.000075, 0.0003),
    "gemini-1.5-pro": (0.00125, 0.005),
    "grok-2-latest": (0.002, 0.01),
    "grok-2": (0.002, 0.01),
    "luna-demo": (0.0, 0.0),
}


def estimate_tokens(text: str) -> int:
    if not text:
        return 0
    return max(1, (len(text) + 3) // 4)


def estimate_cost(model: str, prompt_tokens: int, completion_tokens: int) -> float:
    prompt_rate, completion_rate = COST_PER_1K.get(model, (0.0005, 0.0015))
    return round((prompt_tokens / 1000) * prompt_rate + (completion_tokens / 1000) * completion_rate, 6)


def record_usage(
    db: Session,
    *,
    conversation_id: int | None,
    provider: str,
    model: str,
    prompt_text: str,
    completion_text: str,
    fallback_from: str | None = None,
) -> UsageRecord:
    prompt_tokens = estimate_tokens(prompt_text)
    completion_tokens = estimate_tokens(completion_text)
    row = UsageRecord(
        conversation_id=conversation_id,
        provider=provider,
        model=model,
        prompt_tokens=prompt_tokens,
        completion_tokens=completion_tokens,
        estimated_cost_usd=estimate_cost(model, prompt_tokens, completion_tokens),
        fallback_from=fallback_from,
    )
    db.add(row)
    db.commit()
    db.refresh(row)
    return row


def usage_summary(db: Session) -> dict:
    rows = db.query(UsageRecord).all()
    by_provider: dict[str, dict[str, float | int]] = {}
    for row in rows:
        bucket = by_provider.setdefault(
            row.provider,
            {"requests": 0, "prompt_tokens": 0, "completion_tokens": 0, "estimated_cost_usd": 0.0},
        )
        bucket["requests"] = int(bucket["requests"]) + 1
        bucket["prompt_tokens"] = int(bucket["prompt_tokens"]) + row.prompt_tokens
        bucket["completion_tokens"] = int(bucket["completion_tokens"]) + row.completion_tokens
        bucket["estimated_cost_usd"] = round(float(bucket["estimated_cost_usd"]) + row.estimated_cost_usd, 6)
    return {
        "requests": len(rows),
        "prompt_tokens": sum(row.prompt_tokens for row in rows),
        "completion_tokens": sum(row.completion_tokens for row in rows),
        "estimated_cost_usd": round(sum(row.estimated_cost_usd for row in rows), 6),
        "by_provider": by_provider,
    }
