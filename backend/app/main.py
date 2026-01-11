"""
Main FastAPI application for the Multimodal RAG System
"""
import logging
from contextlib import asynccontextmanager
from datetime import datetime

from rich.console import Console
from rich.logging import RichHandler
from rich.table import Table

from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse, HTMLResponse, FileResponse

from app.api.v1.router import api_router
from app.config import settings

# Create Rich console for better output
console = Console()

# Module-level logger (will be fully configured in lifespan)
logger = logging.getLogger("app.main")


@asynccontextmanager
async def lifespan(app: FastAPI):
    """Application lifespan context manager"""

    # Ensure all required directories exist
    settings.ensure_directories()

    # Configure logging after directories are created
    root_logger = logging.getLogger()
    root_logger.setLevel(getattr(logging, settings.log_level))

    # Remove any existing handlers
    for handler in root_logger.handlers[:]:
        root_logger.removeHandler(handler)

    # Rich handler for console with beautiful formatting
    rich_handler = RichHandler(
        console=console,
        show_time=True,
        show_level=True,
        show_path=False,  # Don't show file path to keep it clean
        rich_tracebacks=True,  # Beautiful tracebacks
        tracebacks_show_locals=True
    )
    rich_handler.setLevel(getattr(logging, settings.log_level))

    # File handler with plain text
    file_handler = logging.FileHandler(settings.log_file_path)
    file_handler.setLevel(getattr(logging, settings.log_level))
    file_formatter = logging.Formatter(
        '%(asctime)s - %(name)s - %(levelname)s - %(message)s',
        datefmt='%Y-%m-%d %H:%M:%S'
    )
    file_handler.setFormatter(file_formatter)

    # Add handlers
    root_logger.addHandler(rich_handler)
    root_logger.addHandler(file_handler)

    # Startup banner
    console.print("\n[bold blue]🚀 Starting Multimodal RAG System...[/bold blue]\n", style="bold")
    
    # CRITICAL: Validate GPU availability before proceeding
    console.print("[yellow]⚡ Validating GPU availability...[/yellow]")
    try:
        from app.utils.gpu_check import validate_gpu_availability, get_gpu_info
        validate_gpu_availability()
        gpu_info = get_gpu_info()
        console.print(f"[green][OK] GPU Validated: {gpu_info['gpu_name']} ({gpu_info['total_memory_gb']:.1f} GB)[/green]")
    except RuntimeError as e:
        console.print(f"[bold red][FAIL] GPU Validation Failed![/bold red]")
        console.print(f"[red]{str(e)}[/red]")
        root_logger.error(f"GPU validation failed: {e}")
        raise  # Stop application startup if no GPU

    # Create startup info table
    table = Table(title="System Configuration")
    table.add_column("Component", style="cyan", no_wrap=True)
    table.add_column("Status/Value", style="magenta")

    table.add_row("Version", settings.app_version)
    table.add_row("Debug Mode", str(settings.debug))
    table.add_row("GPU Device", gpu_info['gpu_name'])
    table.add_row("CUDA Version", gpu_info['cuda_version'])
    table.add_row("ChromaDB Path", str(settings.chromadb_dir))
    table.add_row("Models Path", str(settings.models_dir))
    table.add_row("Log Level", settings.log_level)

    console.print(table)
    console.print()

    # Fixed f-string syntax
    root_logger.info(f"Application version: {settings.app_version}")
    root_logger.info(f"Debug mode: {settings.debug}")
    root_logger.info(f"ChromaDB path: {settings.chromadb_dir}")
    root_logger.info(f"Models path: {settings.models_dir}")

    console.print("[green][OK] Application startup complete![/green]\n")

    yield

    # Shutdown tasks
    console.print("\n[yellow]⏹️  Shutting down Multimodal RAG System...[/yellow]")
    root_logger.info("Shutting down Multimodal RAG System...")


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
        "timestamp": datetime.utcnow().isoformat() + "Z"
    }


@app.exception_handler(Exception)
async def global_exception_handler(request: Request, exc: Exception):
    """Global exception handler"""
    # Log with rich traceback
    logger.error(
        f"Unhandled exception in {request.method} {request.url.path}: {exc}",
        exc_info=True,
        extra={
            'request_method': request.method,
            'request_url': str(request.url),
            'client_ip': request.client.host if request.client else None
        }
    )

    # Show error in console with rich
    console.print(f"\n[red]❌ Error in {request.method} {request.url.path}: {exc}[/red]")

    return JSONResponse(
        status_code=500,
        content={
            "detail": "Internal server error",
            "request_id": getattr(request.state, 'request_id', None)
        }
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