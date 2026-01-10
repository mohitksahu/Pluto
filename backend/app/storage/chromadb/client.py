"""
ChromaDB client for vector storage
"""
import logging
from typing import List, Dict, Any, Optional
import chromadb
from chromadb.config import Settings

from app.config import settings

logger = logging.getLogger(__name__)


class ChromaDBClient:
    """ChromaDB client for managing vector collections"""

    def __init__(self):
        self.client = None
        self.collection = None
        self._initialize_client()

    def _initialize_client(self):
        """Initialize ChromaDB client"""
        try:
            logger.info(f"Initializing ChromaDB client at: {settings.chromadb_dir}")
            self.client = chromadb.PersistentClient(
                path=str(settings.chromadb_dir),
                settings=Settings(anonymized_telemetry=False)
            )
            self.collection = self.client.get_or_create_collection(
                name=settings.collection_name,
                metadata={"hnsw:space": "cosine"}
            )
            logger.info("ChromaDB client initialized successfully")
        except Exception as e:
            logger.error(f"Failed to initialize ChromaDB: {e}")
            raise

    def add_embeddings(self, embeddings: List[List[float]], metadatas: List[Dict[str, Any]], ids: List[str]):
        """Add embeddings to the collection"""
        try:
            self.collection.add(
                embeddings=embeddings,
                metadatas=metadatas,
                ids=ids
            )
            logger.info(f"Added {len(embeddings)} embeddings to collection")
        except Exception as e:
            logger.error(f"Failed to add embeddings: {e}")
            raise

    def query_embeddings(self, query_embedding: List[float], n_results: int = 10) -> Dict[str, Any]:
        """Query similar embeddings"""
        try:
            results = self.collection.query(
                query_embeddings=[query_embedding],
                n_results=n_results
            )
            return results
        except Exception as e:
            logger.error(f"Failed to query embeddings: {e}")
            raise

    def delete_embeddings(self, ids: List[str]):
        """Delete embeddings by IDs"""
        try:
            self.collection.delete(ids=ids)
            logger.info(f"Deleted {len(ids)} embeddings")
        except Exception as e:
            logger.error(f"Failed to delete embeddings: {e}")
            raise

    def get_collection_count(self) -> int:
        """Get total number of embeddings in collection"""
        try:
            return self.collection.count()
        except Exception as e:
            logger.error(f"Failed to get collection count: {e}")
            return 0

    def reset_collection(self):
        """Reset the entire collection"""
        try:
            self.client.delete_collection(name=settings.collection_name)
            self.collection = self.client.create_collection(
                name=settings.collection_name,
                metadata={"hnsw:space": "cosine"}
            )
            logger.info("Collection reset successfully")
        except Exception as e:
            logger.error(f"Failed to reset collection: {e}")
            raise
