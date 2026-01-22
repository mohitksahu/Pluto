from app.reasoning.llm.llama_reasoner import LlamaReasoner
from app.retrieval.query.multi_query_generator import generate_multi_queries
from app.graph.state import GraphState

class QueryAnalysisNode:
    """Node A: The Strategist (Query Analysis)"""
    def __init__(self):
        self.llama_client = LlamaReasoner()

    async def run(self, state: GraphState) -> GraphState:
        # Use Llama to generate multiple queries
        expanded_queries = await generate_multi_queries(state['query'], self.llama_client)
        state['expanded_queries'] = expanded_queries
        return state
