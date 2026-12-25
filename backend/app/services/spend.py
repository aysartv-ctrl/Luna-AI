"""Daily and monthly spending-limit enforcement for live provider calls."""

from __future__ import annotations

from datetime import datetime, timedelta, timezone

from fastapi import HTTPException
from sqlalchemy.orm import Session

from app.models import Personality, UsageRecord
from app.services.context import get_personality


def _utcnow() -> datetime:
    return datetime.now(timezone.utc)


def spend_limits(db: Session) -> dict[str, float]:
    personality = get_personality(db)
    return {
        "daily_spend_limit_usd": float(getattr(personality, "daily_spend_limit_usd", 0) or 0),
        "monthly_spend_limit_usd": float(getattr(personality, "monthly_spend_limit_usd", 0) or 0),
    }


def _sum_since(db: Session, start: datetime) -> float:
    rows = db.query(UsageRecord).filter(UsageRecord.created_at >= start).all()
    return round(sum(float(row.estimated_cost_usd or 0) for row in rows if row.provider != "demo"), 8)


def current_spend(db: Session) -> dict[str, float]:
    now = _utcnow()
    day_start = datetime(now.year, now.month, now.day, tzinfo=timezone.utc)
    month_start = datetime(now.year, now.month, 1, tzinfo=timezone.utc)
    return {
        "daily_spend_usd": _sum_since(db, day_start),
        "monthly_spend_usd": _sum_since(db, month_start),
        **spend_limits(db),
    }


def enforce_spend_limits(db: Session, provider: str) -> None:
    if provider == "demo":
        return
    snapshot = current_spend(db)
    daily_limit = snapshot["daily_spend_limit_usd"]
    monthly_limit = snapshot["monthly_spend_limit_usd"]
    if daily_limit > 0 and snapshot["daily_spend_usd"] >= daily_limit:
        raise HTTPException(
            status_code=402,
            detail=f"Daily spending limit of ${daily_limit:.2f} has been reached",
        )
    if monthly_limit > 0 and snapshot["monthly_spend_usd"] >= monthly_limit:
        raise HTTPException(
            status_code=402,
            detail=f"Monthly spending limit of ${monthly_limit:.2f} has been reached",
        )


def update_spend_limits(db: Session, daily: float | None, monthly: float | None) -> Personality:
    personality = get_personality(db)
    if daily is not None:
        personality.daily_spend_limit_usd = max(0.0, float(daily))
    if monthly is not None:
        personality.monthly_spend_limit_usd = max(0.0, float(monthly))
    db.commit()
    db.refresh(personality)
    return personality
