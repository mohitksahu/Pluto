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
                
                # Remove markdown code blocks if present
                if json_str.startswith('```'):
                    json_str = json_str.split('```')[1]
                    if json_str.startswith('json'):
                        json_str = json_str[4:]
                    json_str = json_str.strip()
                
                # Handle case where LLM outputs multiple JSON objects or conversational text
                # Strategy: Find JSON objects and extract the one with actual answer content
                import re
                
                # Find all potential JSON objects in the response
                json_pattern = r'\{[^{}]*(?:\{[^{}]*\}[^{}]*)*\}'
                potential_jsons = re.findall(json_pattern, json_str, re.DOTALL)
                
                response_data = None
                
                if potential_jsons:
                    # Try to find the JSON with actual answer (not template placeholders)
                    for json_candidate in reversed(potential_jsons):  # Check from last to first
                        try:
                            parsed = json.loads(json_candidate)
                            # Skip if this looks like a template (contains placeholder text)
                            answer = parsed.get('answer', '')
                            if answer and '<' not in answer and '>' not in answer:
                                # This looks like an actual answer, not a template
                                response_data = parsed
                                break
                        except json.JSONDecodeError:
                            continue
                
                # Fallback: try parsing the whole string
                if response_data is None:
                    response_data = json.loads(json_str)
                
                if response_data is None:
                    raise json.JSONDecodeError("No valid JSON found", json_str, 0)
                
                # Check if this is a refusal
                if response_data.get('refusal', False):
                    state['final_response'] = response_data.get('reason', 'Insufficient evidence in knowledge base.')
                    state['confidence_score'] = 0.0
                    state['cited_sources'] = []
                    state['evidence_sufficient'] = False
                else:
                    # Valid answer with evidence - now validate answer quality
                    answer = response_data.get('answer', raw_response)
                    confidence = response_data.get('confidence', 0.5)
                    cited_sources = response_data.get('cited_sources', [])
                    
                    # ANSWER SUFFICIENCY VALIDATION
                    answer_validated, validated_answer, validated_confidence = self._validate_answer_quality(
                        answer, query, retrieved_docs, confidence
                    )
                    
                    if answer_validated:
                        state['final_response'] = validated_answer
                        state['confidence_score'] = validated_confidence
                        state['cited_sources'] = cited_sources
                        state['evidence_sufficient'] = True
                    else:
                        # Answer failed validation (too short, entity-only, etc.)
                        state['final_response'] = validated_answer  # Contains limitation statement
                        state['confidence_score'] = validated_confidence  # Reduced confidence
                        state['cited_sources'] = cited_sources
                        state['evidence_sufficient'] = False
                    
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

    def _validate_answer_quality(self, answer: str, query: str, retrieved_docs: list, confidence: float) -> tuple:
        """
        Validate answer quality to prevent single-word or entity-only responses.
        
        Returns:
            (is_valid, validated_answer, validated_confidence)
        """
        if not answer or not isinstance(answer, str):
            return False, "The available evidence does not provide enough information to answer the question.", 0.2
        
        answer_stripped = answer.strip()
        word_count = len(answer_stripped.split())
        
        # Extract potential entity from query (for "who is X" patterns)
        query_lower = query.lower().strip()
        query_entity = None
        if query_lower.startswith(('who is ', 'what is ', 'explain ', 'describe ', 'tell me about ')):
            # Extract entity after the pattern
            for pattern in ['who is ', 'what is ', 'explain ', 'describe ', 'tell me about ']:
                if query_lower.startswith(pattern):
                    query_entity = query[len(pattern):].strip(' ?.,!"\'')
                    break
        
        # VALIDATION RULES
        # Rule 1: Answer must be at least 4 words
        if word_count < 4:
            logger.warning(f"Answer validation failed: too short ({word_count} words)")
            return False, "The available evidence mentions the entity but does not provide enough information to fully answer the question.", 0.3
        
        # Rule 2: Answer must not be identical to query entity (case-insensitive)
        if query_entity and answer_stripped.lower() == query_entity.lower():
            logger.warning(f"Answer validation failed: entity-only response '{answer_stripped}'")
            return False, f"The available evidence mentions {query_entity} but does not provide enough information to fully answer the question.", 0.3
        
        # Rule 3: Confidence calibration based on evidence strength
        num_sources = len(retrieved_docs)
        calibrated_confidence = confidence
        
        # Single source = lower confidence (max 0.7)
        if num_sources == 1:
            calibrated_confidence = min(confidence, 0.7)
            logger.info(f"Confidence calibrated to {calibrated_confidence:.2f} (single source)")
        # Multiple corroborating sources = higher confidence
        elif num_sources >= 3:
            calibrated_confidence = min(confidence * 1.1, 0.95)  # Boost but cap at 0.95
            logger.info(f"Confidence calibrated to {calibrated_confidence:.2f} (multiple sources)")
        
        # Audio-only evidence with casual mention = reduce confidence
        if num_sources == 1 and retrieved_docs[0].get('metadata', {}).get('modality') == 'audio':
            # Check if answer is just stating what's in the audio without analysis
            if word_count < 15:  # Short audio-derived answers get reduced confidence
                calibrated_confidence = min(calibrated_confidence, 0.6)
                logger.info(f"Confidence calibrated to {calibrated_confidence:.2f} (brief audio mention)")
        
        return True, answer_stripped, calibrated_confidence
