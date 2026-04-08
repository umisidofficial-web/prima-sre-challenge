"""
Prima Tech Challenge - Python API Server
FastAPI application with DynamoDB and S3 integration.
"""

import logging
from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.config import get_settings
from app.routers import users

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s - %(name)s - %(levelname)s - %(message)s",
)
logger = logging.getLogger(__name__)


@asynccontextmanager
async def lifespan(app: FastAPI):
    logger.info("Starting Prima API Server...")
    yield
    logger.info("Shutting down Prima API Server...")


def create_app() -> FastAPI:
    get_settings()  # Validate settings on startup

    app = FastAPI(
        title="Prima Tech Challenge API",
        description="Senior SRE Tech Challenge - User Management API",
        version="1.0.0",
        lifespan=lifespan,
    )

    app.add_middleware(
        CORSMiddleware,
        allow_origins=["*"],
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
    )

    app.include_router(users.router)

    @app.get("/health", tags=["Health"])
    async def health_check():
        """Liveness probe endpoint."""
        return {"status": "healthy"}

    @app.get("/ready", tags=["Health"])
    async def readiness_check():
        """Readiness probe endpoint."""
        return {"status": "ready"}

    return app


app = create_app()
