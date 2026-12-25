from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app import __version__
from app.config import Settings, get_settings
from app.database import get_db
from app.auth import auth_is_required
from app.providers.catalog import any_real_provider_configured
from app.schemas import HealthResponse


router = APIRouter(tags=["health"])


@router.get("/api/health", response_model=HealthResponse)
def health(db: Session = Depends(get_db), settings: Settings = Depends(get_settings)) -> HealthResponse:
    demo_mode = not any_real_provider_configured(db, settings)
    return HealthResponse(
        status="ok",
        app=settings.app_name,
        version=__version__,
        demo_mode=demo_mode,
        auth_required=auth_is_required(db, settings),
    )
