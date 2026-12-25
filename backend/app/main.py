"""Luna AI FastAPI application."""

from __future__ import annotations

from contextlib import asynccontextmanager
from pathlib import Path

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles

from app.config import get_settings
from app.database import SessionLocal, init_db
from app.logging_setup import configure_logging
from app.pillow_guard import apply_pillow_guards
from app.ratelimit import RateLimitMiddleware
from app.routers import agents, auth, backup, business, chat, conversations, files, health, memory, productivity, usage
from app.routers import settings as settings_router
from app.seed import seed_defaults
from app.services.agent_worker import start_agent_worker, stop_agent_worker
from app.services.agents import recover_interrupted


@asynccontextmanager
async def lifespan(_app: FastAPI):
    configure_logging()
    apply_pillow_guards()
    init_db()
    db = SessionLocal()
    try:
        seed_defaults(db)
        recover_interrupted(db)
    finally:
        db.close()
    start_agent_worker()
    yield
    stop_agent_worker()


def create_app() -> FastAPI:
    apply_pillow_guards()
    settings = get_settings()
    from app import __version__

    app = FastAPI(title=settings.app_name, version=__version__, lifespan=lifespan)
    app.add_middleware(RateLimitMiddleware)

    @app.middleware("http")
    async def security_headers(request, call_next):
        response = await call_next(request)
        response.headers["X-Content-Type-Options"] = "nosniff"
        response.headers["X-Frame-Options"] = "DENY"
        response.headers["Referrer-Policy"] = "no-referrer"
        response.headers["Content-Security-Policy"] = (
            "default-src 'self'; script-src 'self'; style-src 'self' 'unsafe-inline'; "
            "img-src 'self' data: blob:; connect-src 'self'; frame-ancestors 'none'"
        )
        return response
    app.add_middleware(
        CORSMiddleware,
        allow_origins=settings.cors_origin_list,
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
    )

    app.include_router(health.router)
    app.include_router(auth.router)
    app.include_router(conversations.router)
    app.include_router(chat.router)
    app.include_router(files.router)
    app.include_router(memory.router)
    app.include_router(settings_router.router)
    app.include_router(business.router)
    app.include_router(productivity.router)
    app.include_router(agents.router)
    app.include_router(usage.router)
    app.include_router(backup.router)

    static_dir = Path(settings.static_dir)
    assets_dir = static_dir / "assets"
    if assets_dir.exists():
        app.mount("/assets", StaticFiles(directory=assets_dir), name="assets")

    @app.get("/{full_path:path}")
    async def spa(full_path: str):
        if full_path.startswith("api/"):
            return {"detail": "Not found"}
        index = static_dir / "index.html"
        candidate = static_dir / full_path
        if full_path and candidate.is_file():
            return FileResponse(candidate)
        if index.exists():
            return FileResponse(index)
        return {
            "app": settings.app_name,
            "detail": "Frontend build not found. Run the Vite dev server or `npm run build`.",
        }

    return app


app = create_app()
