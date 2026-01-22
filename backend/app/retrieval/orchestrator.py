"""
Retrieval orchestrator for multimodal search
"""
import logging
from typing import List, Dict, Any, Optional
from app.embeddings.models.multimodal_embedder import MultimodalEmbedder
from app.storage.chromadb.client import ChromaDBClient
from app.retrieval.strategies.multimodal_strategy import MultimodalRetrievalStrategy

logger = logging.getLogger(__name__)


class RetrievalOrchestrator:
    """Orchestrates multimodal retrieval across different strategies"""

    def __init__(self):
        self.embedder = MultimodalEmbedder()
        self.vector_store = ChromaDBClient()
        self.strategy = MultimodalRetrievalStrategy()

    def retrieve(self, query: str, top_k: Optional[int] = None, allowed_sources: Optional[List[str]] = None) -> Dict[str, Any]:
        """Retrieve relevant documents for the query with optional source filtering"""
        try:
            if top_k is None:
                top_k = 10  # Default

            logger.info(f"Retrieving documents for query: {query[:50]}...")
            if allowed_sources:
                logger.info(f"[RETRIEVAL] Filtering by allowed sources: {allowed_sources}")

            # Generate query embedding using CLIP (NON-NEGOTIABLE)
            logger.info(f"[RETRIEVAL] Embedding query with CLIP text encoder")
            query_embedding = self.embedder.encode_text([query])[0]
            logger.info(f"[RETRIEVAL] Query vector shape: ({len(query_embedding)},)")

            # FIX 1.1: Retrieve from vector store with source filtering
            raw_results = self.vector_store.query_documents(
                query_embedding, 
                n_results=top_k,
                allowed_sources=allowed_sources
            )

            # Apply multimodal retrieval strategy
            processed_results = self.strategy.process_results(query, raw_results)

            # Format results
            formatted_results = self._format_results(processed_results)

            # HYBRID RETRIEVAL: Intelligent lexical fallback
            # Only trigger for queries likely to benefit from lexical search
            if len(formatted_results) == 0 and self._should_use_lexical_fallback(query):
                logger.warning(f"Semantic retrieval returned 0 results, trying lexical fallback for query: {query}")
                formatted_results = self._lexical_fallback(query, top_k)

            logger.info(f"Retrieved {len(formatted_results)} documents")

            return {
                "query": query,
                "results": formatted_results,
                "total_found": len(formatted_results),
                "strategy_used": "hybrid" if len(formatted_results) > 0 else "multimodal"
            }

        except Exception as e:
            logger.error(f"Retrieval failed: {e}")
            return {
                "query": query,
                "results": [],
                "total_found": 0,
                "error": str(e)
            }

    def _format_results(self, raw_results: Dict[str, Any]) -> List[Dict[str, Any]]:
        """Format raw retrieval results"""
        formatted = []

        if not raw_results.get("documents"):
            return formatted

        documents = raw_results["documents"][0] if isinstance(raw_results["documents"], list) and raw_results["documents"] else raw_results["documents"]
        metadatas = raw_results["metadatas"][0] if isinstance(raw_results["metadatas"], list) and raw_results["metadatas"] else raw_results["metadatas"]
        distances = raw_results["distances"][0] if isinstance(raw_results["distances"], list) and raw_results["distances"] else raw_results["distances"]
        ids = raw_results["ids"][0] if isinstance(raw_results["ids"], list) and raw_results["ids"] else raw_results["ids"]

        for i, (doc, metadata, distance, doc_id) in enumerate(zip(documents, metadatas, distances, ids)):
            formatted.append({
                "id": doc_id,
                "content": doc,
                "metadata": metadata,
                "score": 1.0 - distance,  # Convert distance to similarity score
                "rank": i + 1,
                "source": metadata.get("source", "unknown"),
                "modality": metadata.get("modality", "text")
            })

        return formatted

    def _should_use_lexical_fallback(self, query: str) -> bool:
        """Determine if lexical fallback should be used for this query"""
        query_stripped = query.strip()
        words = query_stripped.split()
        
        # Trigger lexical fallback if:
        # 1. Short query (1-3 words) - likely entity or simple question
        if len(words) <= 3:
            return True
        
        # 2. Query contains capitalized words (likely proper nouns/entities)
        # Check for words that start with capital letter (excluding first word)
        if len(words) > 1:
            capitalized_count = sum(1 for word in words[1:] if word and word[0].isupper())
            if capitalized_count > 0:
                return True
        
        # 3. Definition-style questions ("what is X", "who is X", "explain X")
        query_lower = query_stripped.lower()
        definition_patterns = [
            "what is", "who is", "what are", "who are",
            "explain", "define", "describe",
            "tell me about", "information about"
        ]
        if any(pattern in query_lower for pattern in definition_patterns):
            return True
        
        # For longer, complex queries - don't use lexical fallback
        # Let the system refuse if semantic search failed
        return False

    def _calculate_token_overlap(self, query: str, text: str) -> float:
        """Calculate token overlap ratio between query and text"""
        # Tokenize and normalize
        query_tokens = set(query.lower().split())
        text_tokens = set(text.lower().split())
        
        # Remove common stopwords to focus on meaningful tokens
        stopwords = {'the', 'a', 'an', 'is', 'are', 'was', 'were', 'be', 'been', 'being', 
                     'have', 'has', 'had', 'do', 'does', 'did', 'will', 'would', 'could', 
                     'should', 'may', 'might', 'must', 'can', 'about', 'of', 'for', 'in', 
                     'on', 'at', 'to', 'from', 'with', 'by'}
        
        query_tokens = query_tokens - stopwords
        text_tokens = text_tokens - stopwords
        
        if not query_tokens:
            return 0.0
        
        # Calculate overlap ratio
        overlap = len(query_tokens.intersection(text_tokens))
        return overlap / len(query_tokens)

    def _lexical_fallback(self, query: str, top_k: int = 10) -> List[Dict[str, Any]]:
        """Intelligent lexical fallback with token overlap matching"""
        try:
            logger.info(f"Running intelligent lexical search for: {query}")
            
            # Get all documents from vector store
            all_docs = self.vector_store.get_documents()
            
            if not all_docs.get("documents"):
                return []
            
            query_lower = query.lower().strip()
            query_stripped = query_lower.strip('?.,!"\'')
            matches = []
            
            documents = all_docs["documents"]
            metadatas = all_docs.get("metadatas", [])
            ids = all_docs.get("ids", [])
            
            for i, doc in enumerate(documents):
                doc_lower = doc.lower()
                match_score = 0.0
                
                # Strong signal: exact substring match (for entities like "Locash")
                if query_stripped in doc_lower:
                    match_score = 0.7
                # Medium signal: token overlap for multi-word queries ("Who is Locash?")
                else:
                    overlap = self._calculate_token_overlap(query_stripped, doc_lower)
                    # Only consider if significant overlap (40% threshold)
                    if overlap >= 0.4:
                        match_score = 0.5 + (overlap * 0.2)  # Score: 0.5-0.7 based on overlap
                
                # Only add if we have a meaningful match
                if match_score > 0.0:
                    metadata = metadatas[i] if i < len(metadatas) else {}
                    doc_id = ids[i] if i < len(ids) else f"lexical_{i}"
                    
                    matches.append({
                        "id": doc_id,
                        "content": doc,
                        "metadata": metadata,
                        "score": match_score,
                        "rank": len(matches) + 1,
                        "source": metadata.get("source", "unknown"),
                        "modality": metadata.get("modality", "text")
                    })
            
            # Sort by score (descending) and limit to top_k
            matches.sort(key=lambda x: x["score"], reverse=True)
            matches = matches[:top_k]
            
            # Update ranks after sorting
            for i, match in enumerate(matches):
                match["rank"] = i + 1
            
            logger.info(f"Lexical search found {len(matches)} matches (filtered and ranked)")
            return matches
            
        except Exception as e:
            logger.error(f"Lexical fallback failed: {e}")
            return []

        return formatted

    def add_documents(self, documents: List[Dict[str, Any]]) -> bool:
        """Add documents to the vector store"""
        try:
            embeddings = []
            metadatas = []
            ids = []

            for doc in documents:
                # Generate embedding based on modality
                if doc.get("modality") == "text":
                    embedding = self.embedder.encode_text([doc["content"]])[0]
                elif doc.get("modality") == "image":
                    # For images, we'd need to process the image first
                    # This is a placeholder
                    embedding = self.embedder.encode_text([doc.get("caption", doc["content"])])[0]
                else:
                    embedding = self.embedder.encode_text([doc["content"]])[0]

                embeddings.append(embedding.tolist())
                metadatas.append(doc.get("metadata", {}))
                ids.append(doc.get("id", f"doc_{len(ids)}"))

            self.vector_store.add_embeddings(embeddings, metadatas, ids)

            logger.info(f"Added {len(documents)} documents to vector store")
            return True

        except Exception as e:
            logger.error(f"Failed to add documents: {e}")
            return False
