"""
Retrieval orchestrator for multimodal search
"""
import logging
from typing import List, Dict, Any, Optional
from app.embeddings.models.clip_embedder import CLIPEmbedder
from app.storage.chromadb.client import ChromaDBClient
from app.retrieval.strategies.multimodal_strategy import MultimodalRetrievalStrategy

logger = logging.getLogger(__name__)


class RetrievalOrchestrator:
    """Orchestrates multimodal retrieval across different strategies"""

    def __init__(self):
        self.embedder = CLIPEmbedder()
        self.vector_store = ChromaDBClient()
        self.strategy = MultimodalRetrievalStrategy()

    def retrieve(self, query: str, top_k: Optional[int] = None) -> Dict[str, Any]:
        """Retrieve relevant documents for the query"""
        try:
            if top_k is None:
                top_k = 10  # Default

            logger.info(f"Retrieving documents for query: {query[:50]}...")

            # Generate query embedding
            query_embedding = self.embedder.encode_text([query])[0]

            # Retrieve from vector store
            raw_results = self.vector_store.query_embeddings(query_embedding, n_results=top_k)

            # Apply multimodal retrieval strategy
            processed_results = self.strategy.process_results(query, raw_results)

            # Format results
            formatted_results = self._format_results(processed_results)

            logger.info(f"Retrieved {len(formatted_results)} documents")

            return {
                "query": query,
                "results": formatted_results,
                "total_found": len(formatted_results),
                "strategy_used": "multimodal"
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
