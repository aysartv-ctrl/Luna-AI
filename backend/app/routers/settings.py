from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel, Field
from sqlalchemy.orm import Session

from app.auth import require_auth
from app.config import Settings, get_settings
from app.database import get_db
from app.crypto import encrypt_secret
from app.models import Personality, ProviderConfig
from app.pricing import catalog_payload
from app.providers.catalog import PROVIDER_META, list_providers
from app.providers.probe import list_available_models, test_provider_connection
from app.schemas import PersonalityOut, PersonalityUpdate, ProviderOut, ProviderUpdate
from app.services.context import get_personality
from app.services.spend import current_spend, update_spend_limits


router = APIRouter(prefix="/api", tags=["settings"], dependencies=[Depends(require_auth)])


@router.get("/personality", response_model=PersonalityOut)
def read_personality(db: Session = Depends(get_db)) -> Personality:
    return get_personality(db)


@router.put("/personality", response_model=PersonalityOut)
def update_personality(payload: PersonalityUpdate, db: Session = Depends(get_db)) -> Personality:
    personality = get_personality(db)
    for field, value in payload.model_dump(exclude_unset=True).items():
        setattr(personality, field, value)
    db.commit()
    db.refresh(personality)
    return personality


@router.get("/providers/catalog")
def read_provider_catalog() -> dict:
    return catalog_payload()


@router.get("/providers", response_model=list[ProviderOut])
def read_providers(db: Session = Depends(get_db), settings: Settings = Depends(get_settings)) -> list[dict]:
    return list_providers(db, settings)


@router.put("/providers/{provider}", response_model=ProviderOut)
def update_provider(
    provider: str,
    payload: ProviderUpdate,
    db: Session = Depends(get_db),
    settings: Settings = Depends(get_settings),
) -> dict:
    if provider not in PROVIDER_META:
        raise HTTPException(status_code=404, detail="Unknown provider")
    row = db.query(ProviderConfig).filter(ProviderConfig.provider == provider).first()
    if row is None:
        row = ProviderConfig(provider=provider)
        db.add(row)
    if payload.clear_api_key:
        row.api_key = None
    elif payload.api_key:
        row.api_key = encrypt_secret(payload.api_key.strip())
    if payload.base_url is not None:
        row.base_url = payload.base_url.strip() or None
    if payload.default_model is not None:
        row.default_model = payload.default_model.strip() or None
    if payload.enabled is not None:
        row.enabled = payload.enabled
    db.commit()
    return next(item for item in list_providers(db, settings) if item["provider"] == provider)


class ProviderTestRequest(BaseModel):
    provider: str
    api_key: str | None = None
    base_url: str | None = None
    model: str | None = None


class SpendLimitUpdate(BaseModel):
    daily_spend_limit_usd: float | None = Field(default=None, ge=0)
    monthly_spend_limit_usd: float | None = Field(default=None, ge=0)


@router.post("/providers/test")
async def test_provider(
    payload: ProviderTestRequest,
    db: Session = Depends(get_db),
    settings: Settings = Depends(get_settings),
) -> dict:
    result = await test_provider_connection(
        db,
        settings,
        payload.provider,
        api_key=payload.api_key,
        base_url=payload.base_url,
        model=payload.model,
    )
    result.pop("api_key", None)
    return result


@router.get("/providers/models")
async def provider_models(
    provider: str | None = None,
    db: Session = Depends(get_db),
    settings: Settings = Depends(get_settings),
) -> dict:
    return await list_available_models(db, settings, provider)


@router.get("/spend-limits")
def read_spend_limits(db: Session = Depends(get_db)) -> dict:
    return current_spend(db)


@router.put("/spend-limits")
def write_spend_limits(payload: SpendLimitUpdate, db: Session = Depends(get_db)) -> dict:
    update_spend_limits(db, payload.daily_spend_limit_usd, payload.monthly_spend_limit_usd)
    return current_spend(db)
