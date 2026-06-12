import logging
from contextlib import asynccontextmanager
from pathlib import Path

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles
from starlette.types import Scope

from app.config import settings
from app.core.logging_config import setup_logging
from app.routes import chat, upload

logger = logging.getLogger(__name__)

FRONTEND_DIR = Path(__file__).resolve().parent.parent / "frontend"

_NO_CACHE = "no-cache, no-store, must-revalidate"


class NoCacheStaticFiles(StaticFiles):
    """StaticFiles that disables browser caching.

    The UI is iterated on frequently, so we never want a browser serving a
    stale ``app.js``/``styles.css`` that could silently drop new request fields.
    """

    async def get_response(self, path: str, scope: Scope):
        response = await super().get_response(path, scope)
        response.headers["Cache-Control"] = _NO_CACHE
        return response

OPENAPI_TAGS = [
    {"name": "health", "description": "Liveness and readiness probes."},
    {"name": "upload", "description": "Upload and index one or more PDFs."},
    {"name": "chat", "description": "Ask grounded questions; supports streaming and memory."},
]


@asynccontextmanager
async def lifespan(_: FastAPI):
    setup_logging()
    logger.info(
        "Starting application.",
        extra={"app": settings.app_name, "version": settings.app_version,
               "environment": settings.environment},
    )
    yield
    logger.info("Shutting down application.")


def create_app() -> FastAPI:
    """Application factory — keeps construction testable and import side-effect free."""
    app = FastAPI(
        title=settings.app_name,
        version=settings.app_version,
        description="Chat with PDF RAG application API.",
        openapi_tags=OPENAPI_TAGS,
        lifespan=lifespan,
    )

    app.add_middleware(
        CORSMiddleware,
        allow_origins=settings.cors_origins,
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
    )

    app.include_router(upload.router)
    app.include_router(chat.router)

    @app.get("/health", tags=["health"])
    async def health() -> dict[str, str]:
        """Lightweight liveness probe used by load balancers and orchestrators."""
        return {"status": "ok"}

    # Serve the vanilla JS/HTML/CSS single-page UI from the same origin (no CORS needed).
    if FRONTEND_DIR.is_dir():
        app.mount("/static", NoCacheStaticFiles(directory=FRONTEND_DIR), name="static")

        @app.get("/", include_in_schema=False)
        async def index() -> FileResponse:
            return FileResponse(
                FRONTEND_DIR / "index.html",
                headers={"Cache-Control": _NO_CACHE},
            )
    else:
        logger.warning("Frontend directory not found at %s; UI disabled.", FRONTEND_DIR)

    return app


app = create_app()
