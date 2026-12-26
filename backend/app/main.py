import os
import logging
from logging.handlers import RotatingFileHandler
import warnings
import shutil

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
from app.config import settings

console = Console()
logger = logging.getLogger("app.main")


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
    
    # Reuse the same ONNX sessions as retrieval. Whisper loads on first audio use.
    from app.embeddings.manager import EmbeddingsManager
    embeddings = EmbeddingsManager()
    dimension = len(embeddings.embed_text("test"))
    console.print(f"[dim]CLIP ready: {dimension}D vectors[/dim]")
    console.print(f"[dim]Ollama text: {settings.ollama_model} at {settings.ollama_host}[/dim]")
    console.print(f"[dim]Ollama vision: {settings.ollama_vision_model or 'auto'} "
                  f"at {settings.ollama_vision_host or settings.ollama_host}[/dim]")

    # Check vector store
    console.print("\n[yellow]📚 Checking knowledge base...[/yellow]")
    try:
        from app.storage.vector_store import VectorStore
        vs = VectorStore()
        info = vs.get_collection_info()
        points = info.get('points_count', 0)
        if points > 0:
            console.print(f"[green][OK] Knowledge base: {points} vectors indexed[/green]")
        else:
            console.print("[yellow][INFO] Knowledge base empty - upload documents to begin[/yellow]")
    except Exception as e:
        console.print(f"[yellow][WARN] Vector store: {e}[/yellow]")
    
    root_logger.info(f"Application version: {settings.app_version}")
    console.print("\n[green][OK] Application startup complete![/green]\n")
    
    yield
    
    console.print("\n[yellow]⏹️  Shutting down...[/yellow]")
    root_logger.info("Shutting down Multimodal RAG System...")


# Create FastAPI app
app = FastAPI(
    title=settings.app_name,
    version=settings.app_version,
    description="Multimodal RAG System with CLIP embeddings",
    lifespan=lifespan,
    debug=settings.debug
)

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
    logger.error(f"Error in {request.method} {request.url.path}: {exc}", exc_info=True)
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