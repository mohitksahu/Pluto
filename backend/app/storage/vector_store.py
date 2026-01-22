"""
Vector Store - High-level interface for vector storage operations
"""
import logging
from typing import List, Dict, Any, Optional
from pathlib import Path
import uuid
import shutil
import os

from app.storage.chromadb.client import ChromaDBClient
from app.embeddings.manager import EmbeddingsManager
from app.config import settings

logger = logging.getLogger(__name__)


def reset_vector_store(db_path: Optional[str] = None) -> bool:
    """
    Force delete the ChromaDB directory to clear all previous documents.
    Provides a "clean slate" to prevent semantic drift from old data.
    
    Args:
        db_path: Path to ChromaDB directory. Defaults to settings.chromadb_dir
        
    Returns:
        True if successful, False otherwise
    """
    if db_path is None:
        db_path = str(settings.chromadb_dir)
    
    if os.path.exists(db_path):
        logger.info(f"[RESET] Clearing previous memory at {db_path}...")
        try:
            # Try to remove the directory
            shutil.rmtree(db_path)
            os.makedirs(db_path, exist_ok=True)
            logger.info("[RESET] Memory cleared. Starting fresh.")
            return True
        except OSError as e:
            if e.errno == 16:  # Device or resource busy
                logger.warning("Database file is locked. Attempting to close connections...")
                # On Windows, we might need to wait or force close
                import time
                time.sleep(2)  # Wait a bit
                try:
                    shutil.rmtree(db_path)
                    os.makedirs(db_path, exist_ok=True)
                    logger.info("[RESET] Memory cleared after waiting.")
                    return True
                except Exception as e2:
                    logger.error(f"Still failed to clear memory: {e2}")
                    return False
            else:
                logger.error(f"Could not clear memory: {e}")
                return False
    else:
        logger.info(f"No existing vector store found at {db_path}. Will create new.")
        os.makedirs(db_path, exist_ok=True)
        return True


class VectorStore:
    """High-level interface for vector storage and retrieval"""

    def __init__(self):
        self.chroma_client = ChromaDBClient()
        self.embeddings_manager = EmbeddingsManager()
        logger.info("VectorStore initialized")

    def add_documents(self, chunks: List[Dict[str, Any]]) -> Dict[str, Any]:
        """
        Add documents with embeddings to vector store
        
        Args:
            chunks: List of chunk dictionaries
            
        Returns:
            Summary of addition operation
        """
        try:
            if not chunks:
                logger.warning("No chunks provided to add_documents")
                return {"status": "skipped", "count": 0}

            embeddings = []
            metadatas = []
            ids = []
            documents = []

            for chunk in chunks:
                # Generate or use existing embedding
                if 'embedding' in chunk:
                    embedding = chunk['embedding']
                else:
                    content = chunk.get('content', chunk.get('text', ''))
                    if not content:
                        logger.warning(f"Skipping chunk with no content: {chunk.get('chunk_id')}")
                        continue
                    embedding = self.embeddings_manager.embed_text(content)

                embeddings.append(embedding)
                
                # Prepare metadata
                metadata = {
                    'source_file': chunk.get('source_file', 'unknown'),
                    'modality': chunk.get('modality', 'text'),
                    'source_type': chunk.get('source_type', 'text'),
                    'chunk_index': chunk.get('chunk_index', 0),
                    'total_chunks': chunk.get('total_chunks', 1),
                }
                
                # Add chunk linking metadata if present
                if chunk.get('prev_chunk_id'):
                    metadata['prev_chunk_id'] = str(chunk['prev_chunk_id'])
                if chunk.get('next_chunk_id'):
                    metadata['next_chunk_id'] = str(chunk['next_chunk_id'])
                
                # Add any additional metadata
                if 'metadata' in chunk:
                    metadata.update(chunk['metadata'])
                
                # Convert non-string values to strings for ChromaDB
                metadata = {k: str(v) if not isinstance(v, (str, int, float, bool)) else v 
                           for k, v in metadata.items()}
                
                metadatas.append(metadata)
                
                # Generate ID
                chunk_id = chunk.get('chunk_id', str(uuid.uuid4()))
                ids.append(chunk_id)
                
                # Document content
                documents.append(chunk.get('content', chunk.get('text', '')))

            # Add to ChromaDB
            self.chroma_client.add_documents(
                embeddings=embeddings,
                metadatas=metadatas,
                ids=ids,
                documents=documents
            )

            logger.info(f"Added {len(embeddings)} documents to vector store")
            
            return {
                "status": "success",
                "count": len(embeddings),
                "collection": settings.collection_name
            }

        except Exception as e:
            logger.error(f"Failed to add documents to vector store: {e}")
            raise

    def query(self, query_text: str, n_results: int = 10, 
              filter_metadata: Optional[Dict[str, Any]] = None) -> Dict[str, Any]:
        """
        Query vector store for similar documents
        
        Args:
            query_text: Query string
            n_results: Number of results to return
            filter_metadata: Optional metadata filters
            
        Returns:
            Query results
        """
        try:
            # Generate query embedding
            query_embedding = self.embeddings_manager.embed_text(query_text)

            # Query ChromaDB
            results = self.chroma_client.query_documents(
                query_embedding=query_embedding,
                n_results=n_results,
                where=filter_metadata
            )

            return results

        except Exception as e:
            logger.error(f"Failed to query vector store: {e}")
            raise

    def delete_by_source(self, source_file: str) -> int:
        """
        Delete all documents from a specific source file
        
        Args:
            source_file: Source file path
            
        Returns:
            Number of documents deleted
        """
        try:
            # Query for documents from this source
            results = self.chroma_client.get_documents(
                where={"source_file": source_file}
            )
            
            if results and results['ids']:
                self.chroma_client.delete_documents(ids=results['ids'])
                count = len(results['ids'])
                logger.info(f"Deleted {count} documents from source: {source_file}")
                return count
            
            return 0

        except Exception as e:
            logger.error(f"Failed to delete documents by source: {e}")
            raise

    def get_stats(self) -> Dict[str, Any]:
        """Get vector store statistics"""
        try:
            count = self.chroma_client.get_document_count()
            
            return {
                "total_documents": count,
                "collection_name": settings.collection_name,
                "embedding_dimension": self.embeddings_manager.get_embedding_dimension()
            }

        except Exception as e:
            logger.error(f"Failed to get stats: {e}")
            return {"error": str(e)}

    def reset(self):
        """Reset the vector store (delete all data)"""
        try:
            self.chroma_client.reset_collection()
            logger.info("Vector store reset successfully")
        except Exception as e:
            logger.error(f"Failed to reset vector store: {e}")
            raise
