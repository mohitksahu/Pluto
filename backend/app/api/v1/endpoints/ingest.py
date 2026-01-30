"""
Ingestion API endpoints
"""
import logging
from pathlib import Path
from typing import List, Dict, Any
from fastapi import APIRouter, UploadFile, File, Form, HTTPException, BackgroundTasks, Header
from fastapi.responses import JSONResponse

from app.ingestion.orchestrator import IngestionOrchestrator
from app.ingestion.validators.file_validator import FileValidator
from app.ingestion.metadata.extractor import MetadataExtractor
from app.config import settings

logger = logging.getLogger(__name__)

router = APIRouter()
ingestion_orchestrator = IngestionOrchestrator()
metadata_extractor = MetadataExtractor()


@router.post("/file", response_model=Dict[str, Any])
async def ingest_file(
    background_tasks: BackgroundTasks,
    file: UploadFile = File(...),
    session_id: str = Header("default", alias="X-Session-ID"),  # ADD THIS LINE
    chunking_strategy: str = Form("character", description="Chunking strategy: character, sentence, or page"),
    chunk_size: int = Form(235, description="Size of each chunk (default 235 for CLIP limit)"),
    chunk_overlap: int = Form(30, description="Overlap between chunks (default 30 chars)")
) -> Dict[str, Any]:
    """
    Ingest a single file for processing

    - **file**: File to ingest (PDF, image, audio, or text)
    - **chunking_strategy**: How to split the content into chunks
    - **chunk_size**: Maximum size of each chunk (default 235 for CLIP)
    - **chunk_overlap**: Overlap between consecutive chunks (default 30)
    """
    try:
        logger.info(f"Ingesting file: {file.filename}")

        # Save uploaded file temporarily
        temp_path = settings.uploads_dir / file.filename
        settings.uploads_dir.mkdir(parents=True, exist_ok=True)

        with open(temp_path, "wb") as buffer:
            content = await file.read()
            buffer.write(content)

        # Validate file
        validator = FileValidator()
        if not validator.validate(temp_path):
            # Clean up temp file
            temp_path.unlink(missing_ok=True)
            raise HTTPException(
                status_code=400,
                detail=f"File validation failed: {validator.errors}"
            )

        # Process file and store in vector database using orchestrator
        result = ingestion_orchestrator.ingest_and_store(
            temp_path,
            session_id=session_id,  # ADD THIS LINE
            chunking_strategy=chunking_strategy,
            chunk_size=chunk_size,
            chunk_overlap=chunk_overlap
        )

        # Add filename field for frontend compatibility
        result['filename'] = file.filename
        
        # Add metadata
        file_metadata = metadata_extractor.extract_file_metadata(temp_path)
        # Ensure we pass a dictionary to the metadata extractor
        if isinstance(result, list):
            processing_metadata = metadata_extractor.extract_processing_metadata({"data": result})
        else:
            processing_metadata = metadata_extractor.extract_processing_metadata(result)
        combined_metadata = metadata_extractor.combine_metadata(file_metadata, processing_metadata)

        result['metadata'] = combined_metadata

        # Schedule cleanup of temp file
        background_tasks.add_task(temp_path.unlink, missing_ok=True)

        if result.get('status') == 'success':
            logger.info(f"Successfully ingested {file.filename}: {result.get('stored_chunks', 0)} chunks stored in vector DB")
            
            # Update topic catalog after successful ingestion
            try:
                from app.storage.qdrant.client import QdrantClientWrapper
                from app.utils.topic_catalog_logger import log_topic_catalog

                qdrant_client = QdrantClientWrapper()
                # TODO: Implement get_unique_topics for Qdrant
                current_topics = []  # Placeholder
                log_topic_catalog(current_topics)
                logger.info(f"Topic catalog updated: {len(current_topics)} topics")
            except Exception as e:
                logger.warning(f"Failed to update topic catalog: {e}")
            
            return result
        else:
            raise HTTPException(
                status_code=500,
                detail=f"Processing failed: {result.get('error', 'Unknown error')}"
            )

    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Failed to ingest file {file.filename}: {e}")
        raise HTTPException(status_code=500, detail=f"Ingestion failed: {str(e)}")


@router.post("/batch", response_model=List[Dict[str, Any]])
async def ingest_batch(
    background_tasks: BackgroundTasks,
    files: List[UploadFile] = File(...),
    chunking_strategy: str = Form("character", description="Chunking strategy: character, sentence, or page"),
    chunk_size: int = Form(235, description="Size of each chunk (default 235 for CLIP limit)"),
    chunk_overlap: int = Form(30, description="Overlap between chunks (default 30 chars)")
) -> List[Dict[str, Any]]:
    """
    Ingest multiple files for batch processing

    - **files**: List of files to ingest
    - **chunking_strategy**: How to split the content into chunks
    - **chunk_size**: Maximum size of each chunk
    - **chunk_overlap**: Overlap between consecutive chunks
    """
    try:
        logger.info(f"Ingesting batch of {len(files)} files")

        if len(files) == 0:
            raise HTTPException(status_code=400, detail="No files provided")

        # Validate batch
        batch_validator = BatchValidator()
        if not batch_validator.validate([]):  # We'll validate individual files below
            raise HTTPException(
                status_code=400,
                detail=f"Batch validation failed: {batch_validator.errors}"
            )

        # Save uploaded files temporarily
        temp_paths = []
        for file in files:
            temp_path = settings.uploads_dir / file.filename
            settings.uploads_dir.mkdir(parents=True, exist_ok=True)

            with open(temp_path, "wb") as buffer:
                content = await file.read()
                buffer.write(content)

            temp_paths.append(temp_path)

        # Validate individual files
        file_validator = FileValidator()
        valid_paths = []
        invalid_files = []

        for temp_path in temp_paths:
            if file_validator.validate(temp_path):
                valid_paths.append(temp_path)
            else:
                invalid_files.append({
                    'file_name': temp_path.name,
                    'errors': file_validator.errors
                })

        if not valid_paths:
            # Clean up temp files
            for temp_path in temp_paths:
                temp_path.unlink(missing_ok=True)
            raise HTTPException(
                status_code=400,
                detail=f"No valid files to process. Invalid files: {invalid_files}"
            )

        # Process batch using orchestrator
        results = ingestion_orchestrator.ingest_batch(
            valid_paths,
            chunking_strategy=chunking_strategy,
            chunk_size=chunk_size,
            chunk_overlap=chunk_overlap
        )

        # Add metadata to each result
        for result in results:
            if result.get('status') == 'success':
                file_path = Path(result['file_path'])
                # Add filename field for frontend compatibility
                result['filename'] = file_path.name
                
                file_metadata = metadata_extractor.extract_file_metadata(file_path)
                # Ensure we pass a dictionary to the metadata extractor
                if isinstance(result, list):
                    processing_metadata = metadata_extractor.extract_processing_metadata({"data": result})
                else:
                    processing_metadata = metadata_extractor.extract_processing_metadata(result)
                combined_metadata = metadata_extractor.combine_metadata(file_metadata, processing_metadata)
                result['metadata'] = combined_metadata

        # Schedule cleanup of temp files
        for temp_path in temp_paths:
            background_tasks.add_task(temp_path.unlink, missing_ok=True)

        successful = sum(1 for r in results if r.get('status') == 'success')
        logger.info(f"Batch ingestion completed: {successful}/{len(results)} files successful")

        return results

    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Failed to ingest batch: {e}")
        raise HTTPException(status_code=500, detail=f"Batch ingestion failed: {str(e)}")


@router.post("/validate", response_model=Dict[str, Any])
async def validate_files(
    files: List[UploadFile] = File(...)
) -> Dict[str, Any]:
    """
    Validate files without processing them

    - **files**: List of files to validate
    """
    try:
        logger.info(f"Validating {len(files)} files")

        # Save uploaded files temporarily
        temp_paths = []
        for file in files:
            temp_path = settings.uploads_dir / f"validate_{file.filename}"
            settings.uploads_dir.mkdir(parents=True, exist_ok=True)

            with open(temp_path, "wb") as buffer:
                content = await file.read()
                buffer.write(content)

            temp_paths.append(temp_path)

        # Validate files
        validation_results = ingestion_service.validate_files(temp_paths)

        # Get detailed summaries
        summaries = []
        for temp_path in temp_paths:
            summary = ingestion_service.get_file_summary(temp_path)
            summaries.append(summary)

        # Clean up temp files
        for temp_path in temp_paths:
            temp_path.unlink(missing_ok=True)

        result = {
            'validation': validation_results,
            'summaries': summaries,
            'total_files': len(files)
        }

        logger.info(f"Validation completed: {validation_results['total_valid']}/{len(files)} files valid")
        return result

    except Exception as e:
        logger.error(f"Failed to validate files: {e}")
        raise HTTPException(status_code=500, detail=f"Validation failed: {str(e)}")


@router.get("/supported-formats", response_model=Dict[str, List[str]])
async def get_supported_formats() -> Dict[str, List[str]]:
    """
    Get list of supported file formats for ingestion
    """
    return {
        "supported_formats": [
            "pdf", "txt", "md", "csv", "json", "xml", "html",
            "jpg", "jpeg", "png", "bmp", "tiff", "tif",
            "mp3", "wav", "flac", "m4a", "aac", "ogg"
        ],
        "chunking_strategies": ["character", "sentence", "page"]
    }