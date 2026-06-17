"""
IsoCDR — Main Application Entry Point
Zero-Trust Content Disarm and Reconstruction Engine
"""

import logging
from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.api.routes import router as api_router
from app.api.ai_assistant import router as ai_router
from app.auth.routes import router as auth_router
from app.config import settings

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s | %(levelname)-8s | %(name)s | %(message)s",
    handlers=[
        logging.StreamHandler(),
        logging.FileHandler(settings.LOGS_DIR / "isocdr.log"),
    ],
)
logger = logging.getLogger("isocdr")


@asynccontextmanager
async def lifespan(app: FastAPI):
    """Application startup and shutdown events."""
    logger.info("=" * 60)
    logger.info("  IsoCDR Zero-Trust CDR Engine Starting...")
    logger.info(f"  Version: {settings.APP_VERSION}")
    logger.info(f"  Debug: {settings.DEBUG}")
    logger.info(f"  Quarantine: {settings.QUARANTINE_DIR}")
    logger.info(f"  Output: {settings.OUTPUT_DIR}")
    logger.info("=" * 60)
    yield
    logger.info("IsoCDR shutting down...")


app = FastAPI(
    title="IsoCDR",
    description=(
        "Zero-Trust Content Disarm and Reconstruction Engine. "
        "Proactively neutralizes file-based threats through isolated sanitization."
    ),
    version=settings.APP_VERSION,
    lifespan=lifespan,
    docs_url="/docs",
    redoc_url="/redoc",
)

# CORS middleware
app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.CORS_ORIGINS,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Include routers
app.include_router(auth_router)
app.include_router(api_router)
app.include_router(ai_router)


@app.get("/", tags=["Health"])
async def root():
    """Health check endpoint."""
    return {
        "name": "IsoCDR",
        "version": settings.APP_VERSION,
        "status": "operational",
        "description": "Zero-Trust Content Disarm and Reconstruction Engine",
    }


@app.get("/health", tags=["Health"])
async def health_check():
    """Detailed health check."""
    return {
        "status": "healthy",
        "version": settings.APP_VERSION,
        "quarantine_dir_exists": settings.QUARANTINE_DIR.exists(),
        "output_dir_exists": settings.OUTPUT_DIR.exists(),
    }
