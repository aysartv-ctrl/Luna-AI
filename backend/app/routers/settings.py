from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from app.auth import require_auth
from app.config import Settings, get_settings
from app.database import get_db
from app.crypto import encrypt_secret
from app.models import Personality, ProviderConfig
from app.pricing import catalog_payload
from app.providers.catalog import PROVIDER_META, list_providers
from app.schemas import PersonalityOut, PersonalityUpdate, ProviderOut, ProviderUpdate
from app.services.context import get_personality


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
