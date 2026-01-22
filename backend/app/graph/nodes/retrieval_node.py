from app.retrieval.orchestrator import RetrievalOrchestrator
from app.retrieval.strategies.multimodal_strategy import multimodal_retrieve
from app.graph.state import GraphState
from app.utils.logging_utils import safe_text
import logging

logger = logging.getLogger(__name__)

class RetrievalNode:
    """Node B: The Librarian (Retrieval - Modality-Agnostic)"""
    def __init__(self):
        self.orchestrator = RetrievalOrchestrator()

    async def run(self, state: GraphState) -> GraphState:
        # MODALITY-AGNOSTIC RETRIEVAL: Accept ALL evidence regardless of modality
        # No intent classification, no filtering - let the LLM see everything
        
        query = state.get('query', '')
        if not query:
            logger.warning("No query provided, skipping retrieval")
            state['retrieved_documents'] = []
            return state
        
        # NOTE: Topic/concept filtering is now handled by the compatibility_gate node
        # This node focuses purely on retrieval - no filtering applied
        
        expanded_queries = state.get('expanded_queries', [])
        logger.info(f"[RETRIEVAL] Retrieving for {len(expanded_queries)} queries: {expanded_queries}")
        
        all_results = []
        modality_counts = {}
        
        for q in expanded_queries:
            results = await multimodal_retrieve(q, self.orchestrator)
            logger.info(f"  Query '{q}': {len(results)} documents retrieved")
            
            if results:
                for i, r in enumerate(results[:2]):  # Log first 2 per query
                    safe_content = safe_text(r.get('content', ''), max_length=80)
                    modality = r.get('modality', 'unknown')
                    modality_counts[modality] = modality_counts.get(modality, 0) + 1
                    logger.info(f"    Doc {i+1}: score={r.get('score', 0):.3f}, modality={modality}, content={safe_content}...")
            
            all_results.extend(results)
        
        # FIX 2: DEDUPLICATE by chunk_id or content hash BEFORE reranking
        deduplicated_results = self._deduplicate_chunks(all_results)
        logger.info(f"[RETRIEVAL] Deduplication: {len(all_results)} -> {len(deduplicated_results)} documents")
        
        # Log modality distribution (for observability)
        logger.info(f"[RETRIEVAL] Total retrieved: {len(deduplicated_results)} documents")
        logger.info(f"[RETRIEVAL] Modality distribution: {modality_counts}")
        logger.info(f"[RETRIEVAL] NO FILTERING APPLIED - All modalities passed to evidence evaluation")
        
        # Update state with deduplicated results
        state['retrieved_documents'] = deduplicated_results
        
        return state
    
    def _deduplicate_chunks(self, results: list) -> list:
        """Remove duplicate chunks by chunk_id or content hash."""
        seen_ids = set()
        seen_content_hashes = set()
        unique_results = []
        
        for result in results:
            # Try deduplication by chunk_id first
            chunk_id = result.get('id') or result.get('chunk_id')
            if chunk_id:
                if chunk_id in seen_ids:
                    continue
                seen_ids.add(chunk_id)
                unique_results.append(result)
            else:
                # Fallback: deduplicate by content hash
                content = result.get('content', '')
                content_hash = hash(content[:200])  # Hash first 200 chars
                if content_hash in seen_content_hashes:
                    continue
                seen_content_hashes.add(content_hash)
                unique_results.append(result)
        
        return unique_results
