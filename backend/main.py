"""FastAPI application entrypoint for agentDOOM."""

from contextlib import asynccontextmanager
from pathlib import Path
import sys

# Ensure project root is on sys.path if launched directly from inside `backend/`.
_ROOT_DIR = str(Path(__file__).resolve().parent.parent)
if _ROOT_DIR not in sys.path:
    sys.path.insert(0, _ROOT_DIR)

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles

from backend.config import get_settings
from backend.database import init_db
from backend.routers import (
    admin_portal,
    applications,
    auth,
    companies,
    directory,
    employees,
    engagement,
    jobs,
    messages,
    networking,
    uploads,
)

settings = get_settings()


@asynccontextmanager
async def lifespan(_app: FastAPI):
    """Initialize database schema and upload directories on startup."""
    settings.UPLOAD_DIR.mkdir(parents=True, exist_ok=True)
    init_db()
    yield


def create_app() -> FastAPI:
    """Create and configure the FastAPI application."""
    application = FastAPI(
        title=settings.APP_NAME,
        version=settings.APP_VERSION,
        description="agentDOOM Job Portal & Professional Networking API (Modules 1 to 10).",
        lifespan=lifespan,
    )

    application.add_middleware(
        CORSMiddleware,
        allow_origins=settings.CORS_ORIGINS,
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
    )

    settings.UPLOAD_DIR.mkdir(parents=True, exist_ok=True)
    application.mount(
        "/uploads",
        StaticFiles(directory=str(settings.UPLOAD_DIR)),
        name="uploads",
    )

    application.include_router(auth.router)
    application.include_router(employees.router)
    application.include_router(companies.router)
    application.include_router(uploads.router)
    application.include_router(directory.router)
    application.include_router(admin_portal.router)
    application.include_router(jobs.router)
    application.include_router(applications.router)
    application.include_router(networking.router)
    application.include_router(messages.router)
    application.include_router(engagement.router)

    @application.get("/api/health", tags=["Health"])
    def health_check() -> dict[str, str]:
        return {"status": "ok", "service": settings.APP_NAME}

    return application


app = create_app()
