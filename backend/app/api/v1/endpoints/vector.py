"""
Vector management endpoints
"""
import logging
from typing import Dict, Any

from fastapi import APIRouter, HTTPException, Depends
from fastapi.responses import JSONResponse

from app.storage.vector_store import VectorStore

logger = logging.getLogger(__name__)

router = APIRouter()


@router.delete("/reset")
async def reset_vector_store() -> Dict[str, Any]:
    """
    Reset the vector store by deleting all embeddings and data.

    This is a destructive operation that cannot be undone.
    Use with caution in development/testing environments.
    """
    try:
        vector_store = VectorStore()
        vector_store.reset()

        logger.info("Vector store reset completed successfully")
        return {
            "status": "success",
            "message": "Vector store has been reset. All embeddings and data have been deleted."
        }

    except Exception as e:
        logger.error(f"Failed to reset vector store: {e}")
        raise HTTPException(
            status_code=500,
            detail=f"Failed to reset vector store: {str(e)}"
        )


@router.get("/stats")
async def get_vector_store_stats() -> Dict[str, Any]:
    """
    Get statistics about the vector store including counts by modality.
    
    Returns:
        Statistics showing total documents and breakdown by modality (text, image, audio)
    """
    try:
        vector_store = VectorStore()
        
        # Get basic stats (total count, collection name, embedding dimension)
        basic_stats = vector_store.get_stats()
        
        # Get all documents to count by modality
        all_docs = vector_store.chroma_client.get_documents()
        
        # Initialize modality counts
        modality_counts = {
            "text": 0,
            "image": 0,
            "audio": 0
        }
        
        # Count documents by modality
        if all_docs and 'metadatas' in all_docs:
            for metadata in all_docs['metadatas']:
                modality = metadata.get('modality', 'unknown')
                if modality in modality_counts:
                    modality_counts[modality] += 1
                # Silently ignore unknown modalities
        
        stats = {
            "total_documents": basic_stats.get('total_documents', 0),
            "modalities": modality_counts,
            "collection": basic_stats.get('collection_name', 'unknown')
        }
        
        logger.info(f"Vector store stats: {stats['total_documents']} total docs, {modality_counts}")
        return stats

    except Exception as e:
        logger.error(f"Failed to get vector store stats: {e}")
        raise HTTPException(
            status_code=500,
            detail=f"Failed to get vector store stats: {str(e)}"
        )