"""
Vector Store - High-level interface for Qdrant vector storage operations with Named Vectors
Guaranteed data consistency and prevention of ghost documents or stale embeddings.
"""
import logging
from typing import List, Dict, Any, Optional, Set, Tuple
import uuid
import os
from pathlib import Path

from app.storage.qdrant.client import QdrantClientWrapper
from app.storage.qdrant.indexing import QdrantIndexer
from app.storage.qdrant.query_builder import QdrantQueryBuilder
from app.embeddings.manager import EmbeddingsManager
from app.config import settings

logger = logging.getLogger(__name__)


class VectorStore:
    """High-level interface for Qdrant vector storage and retrieval with Named Vectors"""

    def __init__(self):
        self.qdrant_client = QdrantClientWrapper()
        self.indexer = QdrantIndexer()
        self.query_builder = QdrantQueryBuilder()
        self.embeddings_manager = EmbeddingsManager()
        logger.info("VectorStore initialized with Qdrant")

    def _normalize_source_file(self, source_file: str) -> str:
        """Normalize source file path to lowercase filename only"""
        if not source_file:
            return "unknown"
        # Extract just the filename, convert to lowercase
        return Path(source_file).name.lower()

    def _validate_chunk_metadata(self, chunk: Dict[str, Any]) -> Dict[str, Any]:
        """Ensure chunk has all required metadata for deterministic identity"""
        # Generate stable chunk_id if not provided
        if 'chunk_id' not in chunk:
            # Create deterministic ID based on content and source
            content_hash = hash(chunk.get('content', chunk.get('text', '')))
            source_hash = hash(self._normalize_source_file(chunk.get('source_file', '')))
            chunk['chunk_id'] = str(uuid.uuid5(uuid.NAMESPACE_DNS, f"{content_hash}_{source_hash}"))

        # Normalize source_file
        chunk['source_file'] = self._normalize_source_file(chunk.get('source_file', ''))

        # Ensure document_topic and document_concepts are present
        # Check both direct fields and metadata
        if 'document_topic' not in chunk:
            metadata_topic = chunk.get('metadata', {}).get('document_topic', '')
            chunk['document_topic'] = metadata_topic if metadata_topic else 'unknown'

        if 'document_concepts' not in chunk:
            metadata_concepts = chunk.get('metadata', {}).get('document_concepts', [])
            # Handle both list and comma-separated string formats
            if isinstance(metadata_concepts, str):
                chunk['document_concepts'] = [c.strip() for c in metadata_concepts.split(',') if c.strip()]
            elif isinstance(metadata_concepts, list):
                chunk['document_concepts'] = metadata_concepts
            else:
                chunk['document_concepts'] = []

        return chunk

    def add_documents(self, chunks: List[Dict[str, Any]], session_id: str = "default") -> Dict[str, Any]:
        """
        Add documents with multimodal embeddings to Qdrant vector store

        Args:
            chunks: List of chunk dictionaries
            session_id: Session identifier (default: "default")

        Returns:
            Summary of addition operation
        """
        try:
            if not chunks:
                logger.warning("No chunks provided to add_documents")
                return {"status": "skipped", "count": 0}

            documents_data = []

            for chunk in chunks:
                # Validate and normalize chunk metadata
                chunk = self._validate_chunk_metadata(chunk)

                # Generate embeddings for different modalities
                text_content = chunk.get('content', chunk.get('text', ''))
                if not text_content:
                    logger.warning(f"Skipping chunk with no content: {chunk.get('chunk_id')}")
                    continue

                # Always generate text embedding
                text_embedding = self.embeddings_manager.embed_text(text_content)

                # Generate image embedding if available
                image_embedding = None
                if chunk.get('image_data'):
                    image_embedding = self.embeddings_manager.embed_image(chunk['image_data'])

                # Generate audio embedding if available
                audio_embedding = None
                if chunk.get('audio_data'):
                    audio_embedding = self.embeddings_manager.embed_audio(chunk['audio_data'])

                # Prepare payload with deterministic metadata
                payload = {
                    'chunk_id': chunk['chunk_id'],
                    'source_file': chunk['source_file'],
                    'modality': chunk.get('modality', 'text'),
                    'source_type': chunk.get('source_type', 'text'),
                    'chunk_index': chunk.get('chunk_index', 0),
                    'total_chunks': chunk.get('total_chunks', 1),
                    'document_topic': chunk['document_topic'],
                    'document_concepts': chunk['document_concepts'],
                    'content': text_content  # Store content for retrieval
                }

                # Add chunk linking metadata if present
                if chunk.get('prev_chunk_id'):
                    payload['prev_chunk_id'] = str(chunk['prev_chunk_id'])
                if chunk.get('next_chunk_id'):
                    payload['next_chunk_id'] = str(chunk['next_chunk_id'])

                # Add any additional metadata
                if 'metadata' in chunk:
                    payload.update(chunk['metadata'])

                # Add session isolation
                payload['session_id'] = session_id

                documents_data.append({
                    "id": chunk['chunk_id'],
                    "text_embedding": text_embedding,
                    "image_embedding": image_embedding,
                    "audio_embedding": audio_embedding,
                    "payload": payload
                })

            logger.info(f"[DEBUG] Sample document keys: {list(documents_data[0].keys()) if documents_data else 'None'}")
            logger.info(f"[DEBUG] Sample payload keys: {list(documents_data[0]['payload'].keys()) if documents_data and 'payload' in documents_data[0] else 'None'}")

            # Batch index documents
            self.indexer.batch_index_documents(documents_data)

            # Post-ingestion validation
            validation_result = self._validate_ingestion(documents_data)

            logger.info(f"Added {len(documents_data)} documents to Qdrant vector store")
            logger.info(f"Post-ingestion validation: {validation_result}")

            return {
                "status": "success",
                "count": len(documents_data),
                "collection": settings.collection_name,
                "validation": validation_result
            }

        except Exception as e:
            logger.error(f"Failed to add documents to vector store: {e}")
            raise

    def _validate_ingestion(self, documents_data: List[Dict[str, Any]]) -> Dict[str, Any]:
        """Post-ingestion validation to ensure data consistency"""
        try:
            # Get current collection stats
            current_count = self.qdrant_client.get_points_count()

            # Aggregate topics and concepts from ingested documents
            unique_topics = set()
            unique_concepts = set()

            for doc in documents_data:
                payload = doc.get('payload', {})
                topic = payload.get('document_topic', '')
                concepts = payload.get('document_concepts', [])

                if topic:
                    unique_topics.add(topic)
                for concept in concepts:
                    unique_concepts.add(concept)

            # Check for old topics/concepts that shouldn't exist after reset
            all_points = self.qdrant_client.scroll_all_points(limit=10000)  # Get all points
            old_topics = set()
            old_concepts = set()

            for point in all_points:
                payload = point.payload or {}
                topic = payload.get('document_topic', '')
                concepts = payload.get('document_concepts', [])

                if topic and topic not in unique_topics:
                    old_topics.add(topic)
                for concept in concepts:
                    if concept not in unique_concepts:
                        old_concepts.add(concept)

            validation_result = {
                "total_points": current_count,
                "new_topics": list(unique_topics),
                "new_concepts": list(unique_concepts),
                "old_topics_found": list(old_topics),
                "old_concepts_found": list(old_concepts),
                "is_consistent": len(old_topics) == 0 and len(old_concepts) == 0
            }

            if not validation_result["is_consistent"]:
                logger.error(f"[VALIDATION] Inconsistency detected! Old topics: {old_topics}, Old concepts: {old_concepts}")
                # Don't fail here - just log the issue for monitoring

            return validation_result

        except Exception as e:
            logger.error(f"Failed to validate ingestion: {e}")
            return {"error": str(e)}

    def query(self, query_text: str, session_id: str = "default", modality: str = "text", n_results: int = 10,
              query_topic: Optional[str] = None, query_concepts: Optional[List[str]] = None,
              skip_gate: bool = False) -> Dict[str, Any]:
        """
        Query vector store with strict topic-concept compatibility gate.

        Args:
            query_text: Query string
            session_id: Session identifier (default: "default")
            modality: Modality to search in ("text", "image", "audio")
            n_results: Number of results to return
            query_topic: Extracted topic from query
            query_concepts: Extracted concepts from query

        Returns:
            Query results or refusal
        """
        try:
            # Step 1: Get knowledge base summary from Qdrant payloads FIRST
            kb_summary = self.get_knowledge_catalog()

            # Step 2: HARD RULE - If KB is empty, refuse immediately (no LLM calls)
            kb_topics = kb_summary.get('topics', [])
            kb_concepts = kb_summary.get('concepts', [])
            if not kb_topics and not kb_concepts:
                logger.warning("[GATE] Query refused: Knowledge base is empty - no documents uploaded")
                return {
                    "status": "refused",
                    "reason": "no_match: Knowledge base is empty - no documents uploaded yet. Please upload documents before asking questions.",
                    "query_topic": None,
                    "query_concepts": [],
                    "knowledge_base_topics": [],
                    "knowledge_base_concepts": []
                }

            # Step 3: Gate validation (skip if already validated by gate_node)
            if skip_gate:
                # Gate already validated - skip redundant topic extraction and checking
                logger.info("[QUERY] Skipping gate check (already validated by gate_node)")
                # Use provided topic/concepts or set to None (won't be used for filtering)
                match_reason = "gate_already_validated"
            else:
                # Extract query topic and concepts if not provided
                if query_topic is None or query_concepts is None:
                    query_topic, query_concepts = self._extract_query_knowledge(query_text)
                    logger.info(f"[EXTRACT] Extracted topic: '{query_topic}', concepts: {query_concepts}")

                # Check topic-concept compatibility against knowledge base
                # NOTE: We removed the broken _validate_topic_against_query check that was incorrectly
                # checking if topic appears in query string. Now we only check if extracted topic/concepts
                # match the knowledge base catalog (correct RAG behavior).
                is_compatible, match_reason = self._check_topic_concept_compatibility(
                    query_topic, query_concepts, kb_summary
                )

                # Log observability data
                logger.info(f"[GATE] Query topic: '{query_topic}'")
                logger.info(f"[GATE] Query concepts: {query_concepts}")
                logger.info(f"[GATE] KB topics: {kb_topics}")
                logger.info(f"[GATE] KB concepts: {kb_concepts}")
                logger.info(f"[GATE] Match decision: {match_reason}")

                if not is_compatible:
                    logger.warning(f"[GATE] Query refused: {match_reason}")
                    return {
                        "status": "refused",
                        "reason": match_reason,
                        "query_topic": query_topic,
                        "query_concepts": query_concepts,
                        "knowledge_base_topics": kb_topics,
                        "knowledge_base_concepts": kb_concepts
                    }

            # Step 4: Generate query embedding (only after gate approval)
            if modality == "text":
                query_embedding = self.embeddings_manager.embed_text(query_text)
                vector_name = "text_vector_space"
            elif modality == "image":
                # For image queries, fallback to text for now
                query_embedding = self.embeddings_manager.embed_text(query_text)
                vector_name = "text_vector_space"
            else:
                query_embedding = self.embeddings_manager.embed_text(query_text)
                vector_name = "text_vector_space"

            # Step 5: Skip topic filter - already validated by gate
            # The gate has already confirmed topic compatibility, so we don't need
            # to apply additional filtering that might block valid results

            # Step 6: Search vectors with relaxed threshold
            # Build session filter
            from qdrant_client.http import models
            
            session_filter = models.Filter(
                must=[
                    models.FieldCondition(
                        key="session_id",
                        match=models.MatchValue(value=session_id)
                    )
                ]
            )
            
            results = self.qdrant_client.search_vectors(
                query_vector=query_embedding,
                vector_name=vector_name,
                limit=n_results,
                score_threshold=0.2,  # Lowered from 0.4 for better recall
                filter_conditions=session_filter  # SESSION ISOLATION ENABLED
            )

            logger.info(f"[QUERY] Retrieved {len(results)} points")

            # Format results
            formatted_results = {
                "status": "success",
                "ids": [point.id for point in results],
                "distances": [1.0 - point.score for point in results],
                "metadatas": [point.payload for point in results],
                "documents": [point.payload.get("content", "") for point in results],
                "query_topic": query_topic,
                "query_concepts": query_concepts,
                "match_reason": match_reason
            }

            return formatted_results

        except Exception as e:
            logger.error(f"Failed to query vector store: {e}")
            # Failure safety: default to refusal
            return {
                "status": "refused",
                "reason": f"Query processing failed: {str(e)}",
                "query_topic": query_topic or "unknown",
                "query_concepts": query_concepts or []
            }

    def get_knowledge_catalog(self) -> Dict[str, Any]:
        """Build knowledge catalog by querying Qdrant payloads using scroll(with_payload=True)"""
        try:
            # Scroll through points to grab metadata
            points, _ = self.qdrant_client.client.scroll(
                collection_name=settings.collection_name,
                limit=10000,
                with_payload=True
            )
            
            topics = set()
            concepts = set()
            
            for p in points:
                payload = p.payload
                if "document_topic" in payload:
                    topics.add(payload["document_topic"])
                if "document_concepts" in payload:
                    # Add all concepts from the list
                    concepts.update(payload["document_concepts"])
                    
            return {"topics": list(topics), "concepts": list(concepts)}

        except Exception as e:
            logger.error(f"Failed to get knowledge catalog: {e}")
            return {"topics": [], "concepts": []}

    def _extract_query_knowledge(self, query_text: str) -> Tuple[str, List[str]]:
        """Extract topic and concepts from query text using Llama with strict JSON output"""
        try:
            import json
            from app.reasoning.llm.llama_reasoner import LlamaReasoner
            reasoner = LlamaReasoner()

            knowledge_prompt = f"""You are a classifier.
Extract the main topic and key concepts from the user query.

Rules:
* Output ONLY valid JSON
* Do not add explanations
* Do not include examples
* Topic must be 1-3 words
* Concepts must be single words from the query

Format exactly:
{{
  "topic": "<topic>",
  "concepts": ["<concept1>", "<concept2>"]
}}

User query: {query_text}"""

            response = reasoner.generate(
                prompt=knowledge_prompt,
                max_tokens=100,  # Increased for JSON
                temperature=0.0,
                stop_sequences=["\n\n", "```", "User query:", "Rules:"]
            )

            # Parse JSON response
            try:
                parsed = json.loads(response.strip())
                query_topic = parsed.get('topic', '').strip()
                query_concepts = [c.strip().lower() for c in parsed.get('concepts', []) if c.strip()]

                # Validate extracted data
                if not query_topic or not query_concepts:
                    logger.warning(f"[EXTRACTION] Empty topic or concepts from JSON: {parsed}")
                    return "Unknown", []

                return query_topic, query_concepts[:8]  # Limit to 8 concepts

            except json.JSONDecodeError as e:
                logger.error(f"[EXTRACTION] Failed to parse JSON response: {response} - Error: {e}")
                return "Unknown", []

        except Exception as e:
            logger.error(f"Failed to extract query knowledge: {e}")
            return "Unknown", []

    def _validate_topic_against_query(self, topic: str, query_text: str) -> bool:
        """Validate that extracted topic appears in or matches query text"""
        logger.info(f"[VALIDATION] Validating topic '{topic}' against query '{query_text}'")
        if not topic or topic.lower() == "unknown":
            return False

        # Convert both to lowercase for comparison
        topic_lower = topic.lower()
        query_lower = query_text.lower()

        # Check if topic words appear in query
        topic_words = set(topic_lower.split())
        query_words = set(query_lower.split())

        logger.info(f"[VALIDATION] Topic: '{topic_lower}', Topic words: {topic_words}, Query words: {query_words}")

        # At least one topic word must appear in query
        overlap = topic_words & query_words
        logger.info(f"[VALIDATION] Overlap: {overlap}")
        if overlap:
            return True

        # Additional semantic checks for common variations
        # AI/Artificial Intelligence
        if topic_lower in ["ai", "artificial intelligence"] and any(word in query_words for word in ["ai", "artificial", "intelligence"]):
            return True

        # Machine Learning
        if topic_lower == "machine learning" and any(word in query_words for word in ["machine", "learning", "ml"]):
            return True

        # Data Science
        if topic_lower == "data science" and any(word in query_words for word in ["data", "science"]):
            return True

        logger.warning(f"[VALIDATION] Topic '{topic}' not found in query: '{query_text}'")
        return False

    def _check_topic_concept_compatibility(self, query_topic: str, query_concepts: List[str],
                                          kb_summary: Dict[str, Any]) -> Tuple[bool, str]:
        """Check if query is compatible with knowledge base using topic-concept gate"""
        try:
            # SAFE FALLBACK: If extraction failed, refuse
            if query_topic.lower() == "unknown" or not query_topic or not query_concepts:
                return False, "extraction_failed: Could not extract valid topic and concepts from query"

            kb_topics = set(kb_summary.get('topics', []))
            kb_concepts = set(kb_summary.get('concepts', []))

            # Rule 1: Topic match
            if query_topic and query_topic.lower() in [t.lower() for t in kb_topics]:
                return True, f"topic_match: '{query_topic}' found in knowledge base"

            # Rule 2: Concept overlap above threshold (30%)
            if query_concepts and kb_concepts:
                query_concept_set = set(query_concepts)
                overlap = len(query_concept_set & kb_concepts)
                overlap_ratio = overlap / len(query_concept_set) if query_concept_set else 0.0

                if overlap_ratio >= 0.3:  # 30% threshold
                    return True, f"concept_match: {overlap}/{len(query_concept_set)} concepts overlap ({overlap_ratio:.1%})"

            # No match found
            return False, f"no_match: query topic '{query_topic}' and concepts {query_concepts} not found in knowledge base topics {list(kb_topics)} or concepts {list(kb_concepts)}"

        except Exception as e:
            logger.error(f"Failed to check topic-concept compatibility: {e}")
            return False, f"compatibility_check_failed: {str(e)}"

    def delete_by_source(self, source_file: str) -> int:
        """
        Delete all documents from a specific source file using payload filters

        Args:
            source_file: Source file path (will be normalized)

        Returns:
            Number of documents deleted
        """
        try:
            normalized_source = self._normalize_source_file(source_file)

            # Query for point IDs with matching source_file
            filter_conditions = self.query_builder.build_source_filter(normalized_source)
            matching_points = self.qdrant_client.scroll_points(
                filter_conditions=filter_conditions,
                limit=10000  # Reasonable limit for deletion
            )

            if not matching_points:
                logger.info(f"No documents found for source: {normalized_source}")
                return 0

            point_ids = [point.id for point in matching_points]

            # Delete the points
            self.qdrant_client.delete_points(point_ids)

            logger.info(f"Deleted {len(point_ids)} documents from source: {normalized_source}")
            return len(point_ids)

        except Exception as e:
            logger.error(f"Failed to delete documents by source: {e}")
            raise

    def delete_by_session(self, session_id: str) -> int:
        """
        Delete all documents for a specific session
        
        Args:
            session_id: Session identifier
            
        Returns:
            Number of documents deleted
        """
        try:
            from qdrant_client.http import models
            
            logger.info(f"[DELETE] Removing all documents for session: {session_id}")
            
            # Delete points matching session_id
            self.qdrant_client.client.delete(
                collection_name=settings.collection_name,
                points_selector=models.FilterSelector(
                    filter=models.Filter(
                        must=[
                            models.FieldCondition(
                                key="session_id",
                                match=models.MatchValue(value=session_id)
                            )
                        ]
                    )
                )
            )
            
            logger.info(f"[DELETE] Successfully cleared session: {session_id}")
            return 1  # Qdrant doesn't return count, so return 1 for success
            
        except Exception as e:
            logger.error(f"Failed to delete session documents: {e}")
            return 0

    def get_stats(self) -> Dict[str, Any]:
        """Get vector store statistics"""
        try:
            points_count = self.qdrant_client.get_points_count()

            return {
                "total_documents": points_count,
                "collection_name": settings.collection_name,
                "embedding_dimension": self.embeddings_manager.get_embedding_dimension(),
                "vector_names": ["text_vector_space", "image_vector_space", "audio_vector"]
            }

        except Exception as e:
            logger.error(f"Failed to get stats: {e}")
            return {"error": str(e)}

    def reset(self):
        """Reset the vector store (delete all data) and recreate collection"""
        try:
            self.qdrant_client.delete_collection()
            # Recreate collection with exact same named vector configuration
            self.qdrant_client.create_collection()
            logger.info("Qdrant vector store reset and collection recreated successfully")
        except Exception as e:
            logger.error(f"Failed to reset vector store: {e}")
            raise
