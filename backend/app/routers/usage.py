from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.auth import require_auth
from app.database import get_db
from app.models import UsageRecord
from app.services.usage import usage_summary


router = APIRouter(prefix="/api/usage", tags=["usage"], dependencies=[Depends(require_auth)])


@router.get("")
def get_usage(db: Session = Depends(get_db)) -> dict:
    return usage_summary(db)


@router.get("/records")
def list_usage(db: Session = Depends(get_db)) -> list[dict]:
    rows = db.query(UsageRecord).order_by(UsageRecord.id.desc()).limit(200).all()
    return [
        {
            "id": row.id,
            "conversation_id": row.conversation_id,
            "provider": row.provider,
            "model": row.model,
            "prompt_tokens": row.prompt_tokens,
            "completion_tokens": row.completion_tokens,
            "estimated_cost_usd": row.estimated_cost_usd,
            "fallback_from": row.fallback_from,
            "created_at": row.created_at.isoformat(),
        }
        for row in rows
    ]
