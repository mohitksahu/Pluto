"""
Main FastAPI application for the Multimodal RAG System
"""
import logging
from contextlib import asynccontextmanager
from pathlib import Path

from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse

from app.api.v1.router import api_router
from app.config import settings

# Configure logging will be done in lifespan after directories are created
# logger = logging.getLogger(__name__)  # Moved to after logging config


@asynccontextmanager
async def lifespan(app: FastAPI):
    """Application lifespan context manager"""

    # Ensure all required directories exist
    settings.ensure_directories()

    # Configure logging after directories are created
    logging.basicConfig(
        level=getattr(logging, settings.log_level),
        format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
        handlers=[
            logging.FileHandler(settings.log_file_path),
            logging.StreamHandler()
        ]
    )

    # Create logger after logging is configured
    logger = logging.getLogger(__name__)

    logger.info("Starting Multimodal RAG System...")
    # Startup tasks
    logger.info(f"Application version: {settings.app_version}")
    logger.info(f"Debug mode: {settings.debug}")
    logger.info(f"ChromaDB path: {settings.chromadb_path}")
    logger.info(f"Models path: {settings.model_download_path}")

    yield

    # Shutdown tasks
    logger.info("Shutting down Multimodal RAG System...")


# Create FastAPI application
app = FastAPI(
    title=settings.app_name,
    version=settings.app_version,
    description="Multimodal Retrieval-Augmented Generation System",
    lifespan=lifespan,
    debug=settings.debug
)

# Add CORS middleware
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],  # Configure appropriately for production
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.get("/health")
async def health_check():
    """Health check endpoint"""
    return {
        "status": "healthy",
        "version": settings.app_version,
        "timestamp": "2024-01-10T00:00:00Z"  # Would use datetime.utcnow() in real implementation
    }


@app.exception_handler(Exception)
async def global_exception_handler(request: Request, exc: Exception):
    """Global exception handler"""
    logger.error(f"Unhandled exception: {exc}", exc_info=True)
    return JSONResponse(
        status_code=500,
        content={"detail": "Internal server error"}
    )


# Include API router
app.include_router(api_router, prefix="/api/v1")


if __name__ == "__main__":
    import uvicorn

    uvicorn.run(
        "app.main:app",
        host=settings.host,
        port=settings.port,
        reload=settings.debug,
        log_level=settings.log_level.lower()
    )