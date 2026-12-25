"""Token estimates and persisted usage/cost tracking."""

from __future__ import annotations

from sqlalchemy.orm import Session

from app.models import UsageRecord
from app.pricing import rates_per_1m


def estimate_tokens(text: str) -> int:
    if not text:
        return 0
    return max(1, (len(text) + 3) // 4)


def estimate_cost(model: str, prompt_tokens: int, completion_tokens: int) -> float:
    prompt_rate, completion_rate = rates_per_1m(model)
    return round((prompt_tokens / 1_000_000) * prompt_rate + (completion_tokens / 1_000_000) * completion_rate, 8)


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
