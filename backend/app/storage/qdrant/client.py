"""
Qdrant client for vector storage with Named Vectors architecture
"""
import logging
from typing import List, Dict, Any, Optional
from qdrant_client import QdrantClient
from qdrant_client.http import models
import requests

from app.config import settings
from app.core.session import matches
from app.storage.vector_store import session_filter, scoped_payload

logger = logging.getLogger(__name__)


class QdrantClientWrapper:
    """Qdrant client with connection pooling"""
    
    _instance = None
    _client = None
    
    def __new__(cls):
        """Singleton pattern for connection reuse"""
        if cls._instance is None:
            cls._instance = super().__new__(cls)
        return cls._instance
    
    def __init__(self):
        if self._client is None:
            self._client = QdrantClient(
                host=settings.qdrant_host,
                port=settings.qdrant_port,
                timeout=30.0,
                prefer_grpc=False  # Use HTTP for better compatibility
            )
            logger.info("Qdrant client initialized")
    
    @property
    def client(self):
        """Get the shared client instance"""
        return self._client
    
    def health_check(self) -> bool:
        """Check Qdrant connection health"""
        try:
            self._client.get_collections()
            return True
        except Exception as e:
            logger.error(f"Qdrant health check failed: {e}")
            return False

    def create_collection(self):
        """Create collection with Named Vectors for multimodal support"""
        try:
            # Define vector configurations for different modalities
            vectors_config = {
                "text_vector_space": models.VectorParams(
                    size=settings.embedding_dimension,
                    distance=models.Distance.COSINE
                ),
                "image_vector_space": models.VectorParams(
                    size=settings.embedding_dimension,
                    distance=models.Distance.COSINE
                ),
                "audio_vector": models.VectorParams(
                    size=settings.embedding_dimension,
                    distance=models.Distance.COSINE
                )
            }

            self.client.recreate_collection(
                collection_name=settings.collection_name,
                vectors_config=vectors_config
            )
            logger.info(f"Created collection '{settings.collection_name}' with Named Vectors")
        except Exception as e:
            logger.error(f"Failed to create collection: {e}")
            raise

    def get_collection(self):
        """Get collection info"""
        try:
            return self.client.get_collection(collection_name=settings.collection_name)
        except Exception as e:
            logger.error(f"Failed to get collection: {e}")
            raise

    def get_points_count(self) -> int:
        """Count points visible to the calling session."""
        try:
            return self.client.count(settings.collection_name, count_filter=session_filter(), exact=True).count
        except Exception as e:
            logger.error(f"Failed to get points count: {e}")
            return 0

    def upsert_points(self, points: List[models.PointStruct]):
        """Upsert points with Named Vectors"""
        try:
            for point in points:
                point.payload = scoped_payload(point.payload)
            self.client.upsert(
                collection_name=settings.collection_name,
                points=points
            )
            logger.info(f"Upserted {len(points)} points to collection")
        except Exception as e:
            logger.error("Upsert failed")
            raise

    def search_vectors(self, query_vector: List[float], vector_name: str, limit: int = 10,
                      score_threshold: float = 0.4, filter_conditions: Optional[models.Filter] = None) -> List[models.ScoredPoint]:
        """Search vectors with Named Vectors and filtering"""
        try:
            scope = session_filter()
            if filter_conditions:
                scope.must.append(filter_conditions)
            search_result = self.client.query_points(
                collection_name=settings.collection_name,
                query=query_vector,
                using=vector_name,
                limit=limit,
                score_threshold=score_threshold,
                query_filter=scope, with_payload=True
            )
            return [row for row in search_result.points if matches(row.payload, row.id, "local")]
        except Exception as e:
            logger.warning("Scoped search failed")
            return []

    def delete_points(self, point_ids: List[str]):
        """Delete points by IDs"""
        try:
            scope = session_filter()
            scope.must.append(models.HasIdCondition(has_id=point_ids))
            self.client.delete(
                collection_name=settings.collection_name,
                points_selector=models.FilterSelector(filter=scope)
            )
            logger.info(f"Deleted {len(point_ids)} points")
        except Exception as e:
            logger.error(f"Failed to delete points: {e}")
            raise

    def delete_collection(self):
        """Delete the entire collection"""
        try:
            self.client.delete_collection(collection_name=settings.collection_name)
            logger.info(f"Deleted collection '{settings.collection_name}'")
        except Exception as e:
            logger.error(f"Failed to delete collection: {e}")
            raise

    def scroll_all_points(self, limit: int = 10000) -> List[models.Record]:
        return self.scroll_points(limit=limit)

    def scroll_points(self, filter_conditions: Optional[models.Filter] = None, limit: int = 1000) -> List[models.Record]:
        """Scroll through points with optional filtering"""
        try:
            scope = session_filter()
            if filter_conditions:
                scope.must.append(filter_conditions)
            scroll_result = self.client.scroll(
                collection_name=settings.collection_name,
                scroll_filter=scope,
                limit=limit,
                with_payload=True
            )
            return [row for row in scroll_result[0] if matches(row.payload, row.id, "local")]
        except Exception as e:
            logger.error(f"Failed to scroll points: {e}")
            return []