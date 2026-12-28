"""Session-scoped Qdrant storage and point retention."""
import time
import uuid
from app.core.session import current_session, matches
from typing import List, Dict, Any, Optional
from qdrant_client import QdrantClient
from qdrant_client.http import models as qmodels
from qdrant_client.http.exceptions import UnexpectedResponse

from app.config import settings
from app.core.logging_config import get_safe_logger

logger = get_safe_logger(__name__)


RETENTION_SECONDS = 86400


def expired():
    return qmodels.FieldCondition(key="created_at", range=qmodels.Range(
        lt=int(time.time()) - RETENTION_SECONDS))


def session_filter(user_id="local", session_id=None):
    sid = current_session()
    if not user_id.strip() or (session_id is not None and session_id != sid):
        raise ValueError("Session mismatch")
    return qmodels.Filter(must=[
        qmodels.FieldCondition(key="user_id", match=qmodels.MatchValue(value=user_id)),
        qmodels.FieldCondition(key="session_id", match=qmodels.MatchValue(value=sid)),
    ], must_not=[expired()])


def scoped_payload(payload):
    if not matches(payload):
        raise ValueError("Missing or mismatched session_id")
    return {**payload, "session_id": current_session(), "created_at": int(time.time())}


class VectorStore:
    """
    Qdrant Vector Store with multi-vector support
    """
    
    _instance = None
    _initialized = False
    
    def __new__(cls):
        if cls._instance is None:
            cls._instance = super(VectorStore, cls).__new__(cls)
        return cls._instance
    
    def __init__(self):
        if VectorStore._initialized:
            return
        
        self.collection_name = settings.collection_name
        self.qdrant_client = QdrantClient(
            host=settings.qdrant_host,
            port=settings.qdrant_port,
            prefer_grpc=settings.qdrant_prefer_grpc
        )
        
        # Vector configurations for multimodal
        self.vector_config = {
            "text_embedding": qmodels.VectorParams(
                size=settings.embedding_dimension,
                distance=qmodels.Distance.COSINE
            ),
            "image_embedding": qmodels.VectorParams(
                size=settings.embedding_dimension,
                distance=qmodels.Distance.COSINE
            ),
            "audio_embedding": qmodels.VectorParams(
                size=settings.embedding_dimension,
                distance=qmodels.Distance.COSINE
            ),
        }
        
        # Ensure collection exists
        self._ensure_collection()
        
        VectorStore._initialized = True
        logger.info(f"[OK] VectorStore initialized: {self.collection_name}")
    
    def _ensure_collection(self):
        """Create collection if it doesn't exist"""
        try:
            collections = self.qdrant_client.get_collections()
            collection_names = [c.name for c in collections.collections]
            
            if self.collection_name not in collection_names:
                logger.info(f"[INFO] Creating collection: {self.collection_name}")
                self._create_collection()
            else:
                logger.info(f"[OK] Collection exists: {self.collection_name}")
                
        except Exception as e:
            logger.error(f"[FAIL] Error with collection: {e}")
            raise
    
    def _create_collection(self):
        """Create the multimodal collection"""
        try:
            self.qdrant_client.create_collection(
                collection_name=self.collection_name,
                vectors_config=self.vector_config,
                optimizers_config=qmodels.OptimizersConfigDiff(
                    indexing_threshold=10000,
                ),
            )
            
            logger.info(f"[OK] Collection created: {self.collection_name}")
            
        except Exception as e:
            logger.error(f"[FAIL] Failed to create collection: {e}")
            raise
    
    def ensure_indexes(self):
        """Create payload indexes for filtering"""
        index_fields = [
            ("session_id", qmodels.PayloadSchemaType.KEYWORD),
            ("created_at", qmodels.PayloadSchemaType.INTEGER),
            ("document_id", qmodels.PayloadSchemaType.KEYWORD),
            ("user_id", qmodels.PayloadSchemaType.KEYWORD),
            ("modality", qmodels.PayloadSchemaType.KEYWORD),
            ("document_topic", qmodels.PayloadSchemaType.KEYWORD),
            ("file_name", qmodels.PayloadSchemaType.KEYWORD),
        ]
        
        schema = self.qdrant_client.get_collection(self.collection_name).payload_schema or {}
        for field_name, field_type in index_fields:
            if field_name in schema:
                if schema[field_name].data_type != field_type:
                    raise RuntimeError(f"Unexpected index type for {field_name}")
                continue
            self.qdrant_client.create_payload_index(
                collection_name=self.collection_name, field_name=field_name,
                field_schema=field_type, wait=True)

    def purge_expired(self):
        """Maintenance only. Never accept a selector from a request."""
        stale = qmodels.Filter(should=[
            qmodels.IsEmptyCondition(is_empty=qmodels.PayloadField(key="session_id")),
            qmodels.FieldCondition(key="session_id", match=qmodels.MatchValue(value="")),
            expired(),
        ])
        self.qdrant_client.delete(self.collection_name,
                                  points_selector=qmodels.FilterSelector(filter=stale), wait=True)

    def records(self, user_id, *, conditions=(), fields=None, limit=None, vectors=False):
        """Session-checked scroll for file lists and ID lookups. Discard partial reads."""
        try:
            scope = session_filter(user_id)
            scope.must.extend(conditions)
            payload = ["session_id", "user_id", *fields] if fields is not None else True
            offset, rows = None, []
            while True:
                page, offset = self.qdrant_client.scroll(
                    collection_name=self.collection_name, scroll_filter=scope,
                    with_payload=payload, with_vectors=vectors, limit=256, offset=offset)
                rows.extend(row for row in page if matches(row.payload, row.id, user_id))
                if offset is None or (limit and len(rows) >= limit):
                    return rows[:limit]
        except Exception:
            logger.warning("Scoped scroll failed")
            return []

    def add_documents(self, documents: List[Dict[str, Any]]) -> Dict[str, Any]:
        """Add documents with embeddings to Qdrant"""
        if not documents:
            return {"status": "success", "indexed": 0}
        
        try:
            points = []
            
            for doc in documents:
                payload = scoped_payload(doc.get('payload'))
                point_id = doc.get('id') or str(uuid.uuid4())
                
                # Build vectors dict
                vectors = {}
                if doc.get('text_embedding'):
                    vectors['text_embedding'] = doc['text_embedding']
                if doc.get('image_embedding'):
                    vectors['image_embedding'] = doc['image_embedding']
                if doc.get('audio_embedding'):
                    vectors['audio_embedding'] = doc['audio_embedding']
                
                if not vectors:
                    continue
                
                point = qmodels.PointStruct(
                    id=point_id,
                    vector=vectors,
                    payload=payload
                )
                points.append(point)
            
            if not points:
                return {"status": "warning", "indexed": 0, "message": "No valid points"}
            
            # Upsert in batches
            batch_size = 100
            total_indexed = 0
            
            for i in range(0, len(points), batch_size):
                batch = points[i:i + batch_size]
                self.qdrant_client.upsert(
                    collection_name=self.collection_name,
                    points=batch,
                    wait=True
                )
                total_indexed += len(batch)
            
            logger.info(f"[OK] Indexed {total_indexed} documents")
            return {"status": "success", "indexed": total_indexed}
            
        except UnexpectedResponse as e:
            if "doesn't exist" in str(e):
                logger.info("[INFO] Collection missing, recreating...")
                self._create_collection()
                self.ensure_indexes()
                return self.add_documents(documents)
            logger.error("Upsert failed")
            raise
        except Exception as e:
            logger.error("Add documents failed")
            raise
    
    def query(
        self,
        query_embedding: List[float],
        session_id: Optional[str] = None,
        vector_name: str = "text_embedding",
        n_results: int = 10,
        score_threshold: float = None,
        filters: Optional[Dict[str, Any]] = None,
    ) -> Dict[str, Any]:
        """Query a single vector space in the vector store"""
        try:
            filters = filters or {}
            user_id = filters.get("user_id", "local")
            query_filter = session_filter(user_id, session_id)
            for key, value in filters.items():
                query_filter.must.append(qmodels.FieldCondition(
                    key=key, match=qmodels.MatchValue(value=value)))

            # Use query_points for qdrant-client >= 1.7.0
            results = self.qdrant_client.query_points(
                collection_name=self.collection_name,
                query=query_embedding,
                using=vector_name,
                query_filter=query_filter,
                limit=n_results,
                score_threshold=score_threshold or settings.similarity_threshold,
                with_payload=True,
            ).points
            
            # Format results
            ids = []
            documents = []
            metadatas = []
            scores = []
            
            for result in results:
                if not matches(result.payload, result.id, user_id):
                    continue
                ids.append(str(result.id))
                payload = result.payload or {}
                documents.append(payload.get('content', ''))
                metadatas.append(payload)
                scores.append(result.score)
            
            return {
                "status": "success",
                "ids": ids,
                "documents": documents,
                "metadatas": metadatas,
                "scores": scores,
                "distances": [1.0 - s for s in scores],
                "vector_space": vector_name
            }
            
        except Exception as e:
            logger.warning("Scoped query failed")
            return []
    
    def query_multimodal(
        self,
        query_embedding: List[float],
        session_id: Optional[str] = None,
        vector_spaces: List[str] = None,
        n_results: int = 10,
        score_threshold: float = None,
        filters: Optional[Dict[str, Any]] = None,
    ) -> Dict[str, Any]:
        """
        Query across multiple vector spaces and merge results.
        
        This searches text_embedding, image_embedding, and audio_embedding
        spaces and returns deduplicated, ranked results.
        
        Args:
            query_embedding: The query vector (from CLIP text encoder)
            session_id: Filter by session
            vector_spaces: Which spaces to search. Defaults to all.
            n_results: Total number of results to return
            score_threshold: Minimum similarity score
            filters: Additional payload filters
            
        Returns:
            Merged and deduplicated results from all vector spaces
        """
        # Default to all vector spaces
        if vector_spaces is None:
            vector_spaces = ["text_embedding", "image_embedding", "audio_embedding"]
        
        all_results = []
        seen_ids = set()
        
        logger.info(f"[MULTIMODAL SEARCH] Searching {len(vector_spaces)} vector spaces: {vector_spaces}")
        
        # Modality-specific thresholds (CLIP cross-modal needs lower threshold)
        modality_thresholds = {
            "text_embedding": score_threshold or settings.similarity_threshold,
            "image_embedding": score_threshold or getattr(settings, 'image_similarity_threshold', 0.20),
            "audio_embedding": score_threshold or getattr(settings, 'audio_similarity_threshold', 0.30),
        }
        
        for vector_space in vector_spaces:
            try:
                # Use modality-specific threshold
                space_threshold = modality_thresholds.get(vector_space, 0.25)
                
                results = self.query(
                    query_embedding=query_embedding,
                    session_id=session_id,
                    vector_name=vector_space,
                    n_results=n_results,  # Get full count from each
                    score_threshold=space_threshold,
                    filters=filters
                )
                
                if not results:
                    return []
                # Log what we got from each space
                result_count = len(results.get('ids', []))
                logger.info(f"[MULTIMODAL SEARCH] {vector_space}: {result_count} results (threshold={space_threshold})")
                
                if results.get('status') != 'success':
                    logger.warning(f"[MULTIMODAL SEARCH] {vector_space} query failed: {results.get('message')}")
                    continue
                
                # Add results with vector space info
                for idx in range(len(results.get('ids', []))):
                    doc_id = results['ids'][idx]
                    
                    # Deduplicate by ID (same document may match in multiple spaces)
                    if doc_id in seen_ids:
                        # Update score if this space gives higher score
                        for r in all_results:
                            if r['id'] == doc_id:
                                new_score = results['scores'][idx]
                                if new_score > r['score']:
                                    r['score'] = new_score
                                    r['matched_vector_space'] = vector_space
                                # Track all spaces this document matched
                                r['matched_spaces'].append(vector_space)
                                break
                        continue
                    
                    seen_ids.add(doc_id)
                    
                    all_results.append({
                        'id': doc_id,
                        'content': results['documents'][idx],
                        'metadata': results['metadatas'][idx],
                        'score': results['scores'][idx],
                        'matched_vector_space': vector_space,
                        'matched_spaces': [vector_space]
                    })
                    
            except Exception as e:
                logger.warning("Scoped multimodal query failed")
                return []
        
        if not all_results:
            return {
                "status": "success",
                "ids": [],
                "documents": [],
                "metadatas": [],
                "scores": [],
                "distances": [],
                "searched_spaces": vector_spaces,
                "total_results": 0
            }
        
        # Sort by score (highest first)
        all_results.sort(key=lambda x: x['score'], reverse=True)
        
        # Limit to n_results
        all_results = all_results[:n_results]
        
        # Format output
        ids = [r['id'] for r in all_results]
        documents = [r['content'] for r in all_results]
        metadatas = []
        scores = [r['score'] for r in all_results]
        
        for r in all_results:
            meta = r['metadata'].copy()
            meta['matched_vector_space'] = r['matched_vector_space']
            meta['matched_spaces'] = r['matched_spaces']
            metadatas.append(meta)
        
        logger.info(f"[MULTIMODAL SEARCH] Found {len(ids)} unique results across {vector_spaces}")
        
        return {
            "status": "success",
            "ids": ids,
            "documents": documents,
            "metadatas": metadatas,
            "scores": scores,
            "distances": [1.0 - s for s in scores],
            "searched_spaces": vector_spaces,
            "total_results": len(ids)
        }
    
    def delete_by_session(self, session_id: str, user_id: str = "local") -> Dict[str, Any]:
        """Delete all documents for a session"""
        try:
            self.qdrant_client.delete(
                collection_name=self.collection_name,
                points_selector=qmodels.FilterSelector(
                    filter=session_filter(user_id, session_id)
                )
            )
            logger.info(f"[OK] Deleted documents for session: {session_id}")
            return {"status": "success"}
        except Exception as e:
            logger.error(f"[FAIL] Delete failed: {e}")
            return {"status": "error", "message": str(e)}
    
    def get_collection_info(self) -> Dict[str, Any]:
        """Get information about the collection"""
        try:
            info = self.qdrant_client.get_collection(self.collection_name)
            return {
                "name": self.collection_name,
                "points_count": info.points_count,
                "indexed_vectors_count": getattr(info, 'indexed_vectors_count', 'N/A'),
                "status": str(info.status),
            }
        except Exception as e:
            logger.error(f"[FAIL] Failed to get collection info: {e}")
            return {"error": str(e)}
    
    def collection_exists(self) -> bool:
        """Check if collection exists"""
        try:
            collections = self.qdrant_client.get_collections()
            return self.collection_name in [c.name for c in collections.collections]
        except Exception:
            return False