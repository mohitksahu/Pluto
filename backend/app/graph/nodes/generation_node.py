from app.reasoning.llm.prompt_builder import build_multimodal_prompt
from app.reasoning.llm.llama_client import LlamaClient
from app.graph.state import GraphState
import json
import logging

logger = logging.getLogger(__name__)

class GenerationNode:
    """Node D: The Writer (Generation with Evidence Gating)"""
    def __init__(self):
        self.llama_client = LlamaClient()

    async def run(self, state: GraphState) -> GraphState:
        try:
            # Build the prompt from retrieved docs with query
            query = state.get('query', '')
            retrieved_docs = state.get('retrieved_documents', [])
            
            prompt = build_multimodal_prompt(retrieved_docs, query)
            raw_response = await self.llama_client.generate(prompt, max_tokens=1000)
            
            # Parse JSON response
            try:
                # Extract JSON from response (handle potential markdown wrapping)
                json_str = raw_response.strip()
                if json_str.startswith('```'):
                    # Remove markdown code blocks
                    json_str = json_str.split('```')[1]
                    if json_str.startswith('json'):
                        json_str = json_str[4:]
                    json_str = json_str.strip()
                
                response_data = json.loads(json_str)
                
                # Check if this is a refusal
                if response_data.get('refusal', False):
                    state['final_response'] = response_data.get('reason', 'Insufficient evidence in knowledge base.')
                    state['confidence_score'] = 0.0
                    state['cited_sources'] = []
                    state['evidence_sufficient'] = False
                else:
                    # Valid answer with evidence
                    state['final_response'] = response_data.get('answer', raw_response)
                    state['confidence_score'] = response_data.get('confidence', 0.5)
                    state['cited_sources'] = response_data.get('cited_sources', [])
                    state['evidence_sufficient'] = True
                    
            except json.JSONDecodeError as e:
                logger.error(f"Failed to parse JSON response: {e}")
                logger.error(f"Raw response: {raw_response}")
                # Fallback: treat as refusal if JSON parsing fails
                state['final_response'] = "Unable to generate a valid response. Insufficient evidence or parsing error."
                state['confidence_score'] = 0.0
                state['cited_sources'] = []
                state['evidence_sufficient'] = False
                
            return state
            
        except Exception as e:
            logger.error(f"Generation failed: {e}")
            state['final_response'] = "An error occurred during response generation."
            state['confidence_score'] = 0.0
            state['cited_sources'] = []
            return state
