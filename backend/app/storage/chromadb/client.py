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
        self._initialize_client()

    def _initialize_client(self):
        """Initialize ChromaDB client"""
        try:
            logger.info(f"Initializing ChromaDB client at: {settings.chromadb_dir}")
            self.client = chromadb.PersistentClient(
                path=str(settings.chromadb_dir),
                settings=Settings(
                    anonymized_telemetry=False,
                    allow_reset=True  # Allow collection reset operations
                )
            )
            logger.info("ChromaDB client initialized successfully")
        except Exception as e:
            logger.error(f"Failed to initialize ChromaDB: {e}")
            raise

    def get_collection(self):
        """Get fresh collection reference on-demand"""
        try:
            return self.client.get_or_create_collection(
                name=settings.collection_name,
                metadata={"hnsw:space": "cosine"}
            )
        except Exception as e:
            logger.error(f"Failed to get collection: {e}")
            raise

    def add_embeddings(self, embeddings: List[List[float]], metadatas: List[Dict[str, Any]], ids: List[str]):
        """Add embeddings to the collection"""
        try:
            collection = self.get_collection()
            collection.add(
                embeddings=embeddings,
                metadatas=metadatas,
                ids=ids
            )
            logger.info(f"Added {len(embeddings)} embeddings to collection")
        except Exception as e:
            logger.error(f"Failed to add embeddings: {e}")
            raise

    def add_documents(self, embeddings: List[List[float]], metadatas: List[Dict[str, Any]], ids: List[str], documents: List[str]):
        """Add documents with embeddings to the collection"""
        try:
            collection = self.get_collection()
            collection.add(
                embeddings=embeddings,
                metadatas=metadatas,
                ids=ids,
                documents=documents
            )
            logger.info(f"Added {len(embeddings)} documents to collection")
        except Exception as e:
            logger.error(f"Failed to add documents: {e}")
            raise

    def query_documents(self, query_embedding: List[float], n_results: int = 10, where: Optional[Dict] = None, allowed_sources: Optional[List[str]] = None) -> Dict[str, Any]:
        """Query similar documents with optional source filtering"""
        try:
            # FIX 1.1: Filter by allowed_sources if provided
            if allowed_sources and where is None:
                # Build where clause for source filtering
                where = {"source_file": {"$in": allowed_sources}}
            elif allowed_sources and where:
                # Merge with existing where clause
                if "source_file" not in where:
                    where["source_file"] = {"$in": allowed_sources}
            
            collection = self.get_collection()
            results = collection.query(
                query_embeddings=[query_embedding],
                n_results=n_results,
                where=where
            )
            return results
        except Exception as e:
            logger.error(f"Failed to query documents: {e}")
            raise

    def get_documents(self, ids: Optional[List[str]] = None, where: Optional[Dict] = None) -> Dict[str, Any]:
        """Get documents by IDs or filter"""
        try:
            collection = self.get_collection()
            results = collection.get(
                ids=ids,
                where=where
            )
            return results
        except Exception as e:
            logger.error(f"Failed to get documents: {e}")
            raise

    def delete_documents(self, ids: Optional[List[str]] = None, where: Optional[Dict] = None):
        """Delete documents by IDs or filter"""
        try:
            collection = self.get_collection()
            collection.delete(
                ids=ids,
                where=where
            )
            logger.info(f"Deleted documents: ids={ids}, where={where}")
        except Exception as e:
            logger.error(f"Failed to delete documents: {e}")
            raise

    def get_document_count(self) -> int:
        """Get total number of documents in collection"""
        try:
            collection = self.get_collection()
            return collection.count()
        except Exception as e:
            logger.error(f"Failed to get document count: {e}")
            return 0

    def delete_embeddings(self, ids: List[str]):
        """Delete embeddings by IDs"""
        try:
            collection = self.get_collection()
            collection.delete(ids=ids)
            logger.info(f"Deleted {len(ids)} embeddings")
        except Exception as e:
            logger.error(f"Failed to delete embeddings: {e}")
            raise

    def get_collection_count(self) -> int:
        """Get total number of embeddings in collection"""
        try:
            collection = self.get_collection()
            return collection.count()
        except Exception as e:
            logger.error(f"Failed to get collection count: {e}")
            return 0

    def reset_collection(self):
        """Reset the entire collection"""
        try:
            # Delete collection if it exists
            try:
                self.client.delete_collection(name=settings.collection_name)
            except Exception:
                pass  # Collection might not exist, that's fine
            
            # Create new collection (will be fetched fresh on next use)
            self.client.get_or_create_collection(
                name=settings.collection_name,
                metadata={"hnsw:space": "cosine"}
            )
            logger.info("Collection reset successfully")
        except Exception as e:
            logger.error(f"Failed to reset collection: {e}")
            raise
