from app.reasoning.llm.prompt_builder import build_multimodal_prompt
from app.reasoning.llm.llama_client import LlamaClient
from app.graph.state import GraphState

class GenerationNode:
    """Node D: The Writer (Generation)"""
    def __init__(self):
        self.llama_client = LlamaClient()

    async def run(self, state: GraphState) -> GraphState:
        # Build the prompt from retrieved docs with query
        query = state.get('query', '')
        prompt = build_multimodal_prompt(state['retrieved_documents'], query)
        response = await self.llama_client.generate(prompt)
        state['final_response'] = response
        return state
