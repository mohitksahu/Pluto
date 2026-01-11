from app.retrieval.orchestrator import RetrievalOrchestrator
from app.retrieval.strategies.multimodal_strategy import multimodal_retrieve
from app.graph.state import GraphState
import logging

logger = logging.getLogger(__name__)

class RetrievalNode:
    """Node B: The Librarian (Retrieval)"""
    def __init__(self):
        self.orchestrator = RetrievalOrchestrator()

    async def run(self, state: GraphState) -> GraphState:
        # Retrieve documents for each expanded query
        expanded_queries = state.get('expanded_queries', [])
        logger.info(f"[RETRIEVAL] Retrieving for {len(expanded_queries)} queries: {expanded_queries}")
        
        all_results = []
        for q in expanded_queries:
            results = await multimodal_retrieve(q, self.orchestrator)
            logger.info(f"  Query '{q}': {len(results)} documents retrieved")
            if results:
                for i, r in enumerate(results[:2]):  # Log first 2 per query
                    logger.info(f"    Doc {i+1}: score={r.get('score', 0):.3f}, modality={r.get('modality')}, content={r.get('content', '')[:80]}...")
            all_results.extend(results)
        
        logger.info(f"[RETRIEVAL] Total retrieved: {len(all_results)} documents")
        state['retrieved_documents'] = all_results
        return state
