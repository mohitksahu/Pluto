import os
import asyncio
import logging
from logging.handlers import RotatingFileHandler
import warnings

# Suppress warnings
os.environ["ORT_LOGGING_LEVEL"] = "3"
os.environ["WHISPER_LOG_LEVEL"] = "ERROR"
logging.getLogger("onnxruntime").setLevel(logging.ERROR)
logging.getLogger("fastembed").setLevel(logging.ERROR)
logging.getLogger("uvicorn.error").setLevel(logging.ERROR)
warnings.filterwarnings("ignore", category=UserWarning)

"""
Main FastAPI application for the Multimodal RAG System
"""
from contextlib import asynccontextmanager
from datetime import datetime

from rich.console import Console
from rich.logging import RichHandler

from fastapi import FastAPI, Request
from fastapi.middleware.gzip import GZipMiddleware
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse

from app.api.v1.router import api_router
from app.core.session import SessionMiddleware
from app.services.model_manager import ModelUnavailable, manager
from app.config import settings

console = Console()
logger = logging.getLogger("app.main")


async def expire_points(store):
    while True:
        await asyncio.sleep(600)
        try:
            await asyncio.to_thread(store.purge_expired)
        except Exception:
            logger.error("Point retention check failed")


@asynccontextmanager
async def lifespan(app: FastAPI):
    """Application lifespan context manager"""
    
    # Ensure directories exist
    settings.ensure_directories()
    
    # Configure logging
    root_logger = logging.getLogger()
    root_logger.setLevel(getattr(logging, settings.log_level))
    
    for handler in root_logger.handlers[:]:
        root_logger.removeHandler(handler)
    
    rich_handler = RichHandler(
        console=console,
        show_time=True,
        show_level=True,
        show_path=False,
        rich_tracebacks=True,
    )
    rich_handler.setLevel(getattr(logging, settings.log_level))
    
    file_handler = RotatingFileHandler(
        settings.log_file_path, maxBytes=10 * 1024 * 1024, backupCount=4, encoding="utf-8"
    )
    file_handler.setLevel(getattr(logging, settings.log_level))
    file_handler.setFormatter(logging.Formatter(
        '%(asctime)s - %(name)s - %(levelname)s - %(message)s'
    ))
    
    root_logger.addHandler(rich_handler)
    root_logger.addHandler(file_handler)
    
    console.print("\n[bold blue]🚀 Starting Multimodal RAG System...[/bold blue]\n")
    
    # Model weights stay cold until a real request needs them.
    from app.storage.vector_store import VectorStore
    store = VectorStore()
    await asyncio.to_thread(store.ensure_indexes)
    await asyncio.to_thread(store.purge_expired)

    root_logger.info(f"Application version: {settings.app_version}")
    console.print("\n[green][OK] Application startup complete![/green]\n")
    
    await manager.start()
    cleanup = asyncio.create_task(expire_points(store))
    try:
        yield
    finally:
        cleanup.cancel()
        await asyncio.gather(cleanup, return_exceptions=True)
        await manager.stop()
    
    console.print("\n[yellow]⏹️  Shutting down...[/yellow]")
    root_logger.info("Shutting down Multimodal RAG System...")


# Create FastAPI app
app = FastAPI(
    title=settings.app_name,
    version=settings.app_version,
    description="Multimodal RAG System with EmbeddingGemma 2",
    lifespan=lifespan,
    debug=settings.debug
)

app.add_middleware(SessionMiddleware)

# CORS middleware
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# GZIP compression
app.add_middleware(GZipMiddleware, minimum_size=1000)


@app.get("/api/v1/models/status")
def model_status():
    return manager.status()


@app.exception_handler(ModelUnavailable)
async def unavailable(request: Request, exc: ModelUnavailable):
    return JSONResponse(status_code=503, content={"detail": str(exc)}, headers={"Retry-After": "5"})


@app.get("/health")
async def health_check():
    """Health check endpoint"""
    return {
        "status": "healthy",
        "version": settings.app_version,
        "timestamp": datetime.utcnow().isoformat() + "Z"
    }


@app.exception_handler(Exception)
async def global_exception_handler(request: Request, exc: Exception):
    """Global exception handler"""
    logger.error("Request failed: %s", type(exc).__name__)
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
    )