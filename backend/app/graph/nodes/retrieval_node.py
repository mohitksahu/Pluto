from app.retrieval.orchestrator import RetrievalOrchestrator
from app.retrieval.strategies.multimodal_strategy import multimodal_retrieve
from app.graph.state import GraphState

class RetrievalNode:
    """Node B: The Librarian (Retrieval)"""
    def __init__(self):
        self.orchestrator = RetrievalOrchestrator()

    async def run(self, state: GraphState) -> GraphState:
        # Retrieve documents for each expanded query
        all_results = []
        for q in state['expanded_queries']:
            results = await multimodal_retrieve(q, self.orchestrator)
            all_results.extend(results)
        state['retrieved_documents'] = all_results
        return state
