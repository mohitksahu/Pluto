"""
Ingestion API Endpoints - Fixed parameter handling
"""
import shutil
import uuid
from pathlib import Path
from typing import Optional, List
from fastapi import APIRouter, UploadFile, File, Form, HTTPException, BackgroundTasks
from pydantic import BaseModel

from app.config import settings
from app.core.session import current_session
from app.services.chat_history import history_key
from app.core.logging_config import get_safe_logger
from app.services.model_manager import ModelUnavailable
from app.ingestion.orchestrator import IngestionOrchestrator
from app.ingestion.validators.file_validator import FileValidator

logger = get_safe_logger(__name__)
router = APIRouter()

# Initialize components
file_validator = FileValidator()
ingestion_orchestrator = IngestionOrchestrator()


class IngestionResponse(BaseModel):
    status: str
    message: str
    file_name: str
    document_id: str
    session_id: str
    chunks: int = 0
    indexed: int = 0
    topic: Optional[str] = None
    concepts: Optional[List[str]] = None


class IngestionStatusResponse(BaseModel):
    status: str
    message: str
    progress: float = 0.0
    task_id: str | None = None


# Track background task status
_ingestion_status = {}


@router.post("/file", response_model=IngestionResponse)
def ingest_file(
    file: UploadFile = File(...),
    user_id: str = Form("local", min_length=1, max_length=256),
    chunking_strategy: Optional[str] = Form("semantic"),
    chunk_size: Optional[int] = Form(None),
    chunk_overlap: Optional[int] = Form(None),
):
    """
    Ingest a single file into the knowledge base
    
    Args:
        file: The file to upload
        chunking_strategy: Strategy for chunking ('semantic', 'fixed', 'sentence')
        chunk_size: Optional custom chunk size
        chunk_overlap: Optional custom overlap
    """
    session_id = current_session()
    
    # Validate file
    if not user_id.strip():
        raise HTTPException(422, "User and session are required")
    is_valid, error_message = file_validator.validate_upload(file)
    if not is_valid:
        raise HTTPException(status_code=400, detail=error_message)
    
    # Save uploaded file
    upload_dir = settings.upload_dir / history_key(user_id.strip(), session_id)
    upload_dir.mkdir(parents=True, exist_ok=True)
    
    # Generate unique filename to avoid conflicts
    file_ext = Path(file.filename).suffix
    document_id = str(uuid.uuid4())
    unique_filename = document_id + file_ext
    file_path = upload_dir / unique_filename
    
    try:
        # Save file
        with open(file_path, "wb") as buffer:
            shutil.copyfileobj(file.file, buffer)
        
        logger.info(f"Stored document_id={document_id}")
        
        # Build metadata
        metadata = {
            "original_filename": file.filename,
            "user_id": user_id.strip(),
            "chunking_strategy": chunking_strategy,
        }
        
        if chunk_size:
            metadata["chunk_size"] = chunk_size
        if chunk_overlap:
            metadata["chunk_overlap"] = chunk_overlap
        
        # Run ingestion
        result = ingestion_orchestrator.ingest_and_store(
            file_path=str(file_path),
            session_id=session_id,
            metadata=metadata
        )
        
        return IngestionResponse(
            status=result.get("status", "success"),
            message=result.get("message", f"Processed {file.filename}"),
            file_name=file.filename,
            document_id=document_id,
            session_id=session_id,
            chunks=result.get("chunks", 0),
            indexed=result.get("indexed", 0),
            topic=result.get("topic"),
            concepts=result.get("concepts")
        )
        
    except Exception as e:
        logger.error(f"Ingestion failed document_id={document_id}")
        # Clean up on failure
        if file_path.exists():
            file_path.unlink()
        if isinstance(e, ModelUnavailable):
            raise
        raise HTTPException(status_code=500, detail="Operation failed")


@router.post("/file/async", response_model=IngestionStatusResponse)
async def ingest_file_async(
    background_tasks: BackgroundTasks,
    file: UploadFile = File(...),
    user_id: str = Form("local", min_length=1, max_length=256),
    chunking_strategy: Optional[str] = Form("semantic"),
):
    """
    Ingest a file asynchronously (for large files)
    Returns immediately and processes in background
    """
    session_id = current_session()
    
    # Validate file
    if not user_id.strip():
        raise HTTPException(422, "User and session are required")
    is_valid, error_message = file_validator.validate_upload(file)
    if not is_valid:
        raise HTTPException(status_code=400, detail=error_message)
    
    # Save uploaded file
    upload_dir = settings.upload_dir / history_key(user_id.strip(), session_id)
    upload_dir.mkdir(parents=True, exist_ok=True)
    
    file_ext = Path(file.filename).suffix
    document_id = str(uuid.uuid4())
    unique_filename = document_id + file_ext
    file_path = upload_dir / unique_filename
    
    # Generate task ID
    task_id = str(uuid.uuid4())
    
    try:
        # Save file
        with open(file_path, "wb") as buffer:
            shutil.copyfileobj(file.file, buffer)
        
        # Initialize status
        _ingestion_status[(session_id, task_id)] = {
            "status": "queued",
            "progress": 0.0,
            "message": "File queued for processing"
        }
        
        # Add to background tasks
        background_tasks.add_task(
            _process_file_background,
            task_id=task_id,
            file_path=str(file_path),
            session_id=session_id,
            metadata={"chunking_strategy": chunking_strategy, "user_id": user_id.strip(),
                      "original_filename": file.filename}
        )
        
        return IngestionStatusResponse(
            status="queued",
            task_id=task_id,
            message=f"File {file.filename} queued. Task ID: {task_id}",
            progress=0.0
        )
        
    except Exception as e:
        logger.error(f"Queue failed document_id={document_id}")
        raise HTTPException(status_code=500, detail="Operation failed")


def _process_file_background(
    task_id: str,
    file_path: str,
    session_id: str,
    metadata: dict
):
    """Background task for file processing"""
    try:
        _ingestion_status[(session_id, task_id)] = {
            "status": "processing",
            "progress": 0.1,
            "message": "Starting processing..."
        }
        
        result = ingestion_orchestrator.ingest_and_store(
            file_path=file_path,
            session_id=session_id,
            metadata=metadata
        )
        
        _ingestion_status[(session_id, task_id)] = {
            "status": "completed",
            "progress": 1.0,
            "message": f"Completed: {result.get('chunks', 0)} chunks indexed"
        }
        
    except Exception as e:
        logger.error(f"Background ingestion failed task_id={task_id}")
        _ingestion_status[(session_id, task_id)] = {
            "status": "failed",
            "progress": 0.0,
            "message": "Ingestion failed"
        }


@router.get("/status/{task_id}", response_model=IngestionStatusResponse)
async def get_ingestion_status(task_id: str):
    """Get status of async ingestion task"""
    session_id = current_session()
    if (session_id, task_id) not in _ingestion_status:
        raise HTTPException(status_code=404, detail="Task not found")
    
    status = _ingestion_status[(session_id, task_id)]
    return IngestionStatusResponse(
        task_id=task_id,
        status=status["status"],
        message=status["message"],
        progress=status["progress"]
    )


@router.post("/batch")
def ingest_batch(
    files: List[UploadFile] = File(...),
    user_id: str = Form("local", min_length=1, max_length=256),
):
    """Ingest multiple files"""
    results = []
    
    for file in files:
        try:
            # Process each file
            response = ingest_file(
                file=file,
                user_id=user_id, chunk_size=None, chunk_overlap=None,
                chunking_strategy="semantic"
            )
            results.append({
                "file": file.filename,
                "status": "success",
                "document_id": response.document_id,
                "chunks": response.chunks
            })
        except Exception as e:
            results.append({
                "file": file.filename,
                "status": "failed",
                "error": "Ingestion failed"
            })
    
    return {
        "status": "completed",
        "results": results,
        "total": len(files),
        "successful": sum(1 for r in results if r["status"] == "success")
    }


@router.delete("/session/{session_id}")
async def delete_session_documents(session_id: str, user_id: str = "local"):
    """Delete all documents for a session"""
    if session_id != current_session():
        raise HTTPException(404, "Session not found")
    try:
        from app.storage.vector_store import VectorStore
        store = VectorStore()
        result = store.delete_by_session(session_id, user_id)
        return result
    except Exception as e:
        logger.error(f"Failed to delete session {session_id}: {e}")
        raise HTTPException(status_code=500, detail="Operation failed")