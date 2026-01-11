from app.reasoning.llm.llama_client import LlamaClient
from app.graph.state import GraphState
import logging

logger = logging.getLogger(__name__)

class GenerationNode:
    """Node D: Plain Text Answer Generation (LLaMA outputs text ONLY)"""
    def __init__(self):
        self.llama_client = LlamaClient()

    async def run(self, state: GraphState) -> GraphState:
        """Generate plain text answer from evidence. NO JSON from LLM."""
        try:
            query = state.get('query', '')
            retrieved_docs = state.get('retrieved_documents', [])
            
            # Combine ALL evidence into ONE context string
            prompt = self._build_plain_text_prompt(retrieved_docs, query)
            
            # Call LLM EXACTLY ONCE with strict parameters
            # Add stop tokens to prevent repetition
            answer_text = await self.llama_client.generate(
                prompt, 
                max_tokens=300,  # Limit output length
                stop_sequences=["\n\nEvidence", "\n\nUser Question", "Answer:", "\n\n\n"]  # Prevent continuation
            )
            answer_text = answer_text.strip()
            
            # Remove any accidental repetitions
            answer_text = self._remove_repetitions(answer_text)
            
            logger.info(f"[GENERATION] LLaMA output (plain text): {answer_text[:100]}...")
            
            # Store plain text answer in state
            # Backend will assemble JSON response with confidence, evidence, etc.
            state['final_response'] = answer_text
            
            return state
            
        except Exception as e:
            logger.error(f"Generation failed: {e}")
            state['final_response'] = "An error occurred during response generation."
            return state

    def _build_plain_text_prompt(self, retrieved_docs: list, query: str) -> str:
        """
        Build simple plain text prompt for LLaMA.
        LLaMA outputs PLAIN TEXT answer - NO JSON, NO metadata, NO sources.
        """
        # Build evidence context - combine ALL evidence into ONE string
        evidence_parts = []
        for idx, doc in enumerate(retrieved_docs[:5], 1):  # Top 5 docs
            content = doc.get('content', '')
            if content:
                evidence_parts.append(f"Evidence {idx}: {content[:300]}")
        
        evidence_context = "\n\n".join(evidence_parts) if evidence_parts else ""
        has_evidence = len(evidence_parts) > 0
        
        # STRICT PLAIN TEXT PROMPT - Enforce single answer, no JSON, no repetition
        prompt = f"""You are a retrieval-grounded assistant.
Answer ONLY using the provided evidence.
If evidence exists, you MUST answer.
Return ONE concise plain-text answer.
Do NOT repeat sentences.
Do NOT output JSON or lists.
Do NOT mention sources or files.

Evidence:
{evidence_context if has_evidence else 'No evidence available.'}

User Question: {query}

Answer (plain text only, no repetition):""" 
        
        return prompt
    
    def _remove_repetitions(self, text: str) -> str:
        """Remove repeated sentences from LLM output."""
        sentences = [s.strip() for s in text.split('.') if s.strip()]
        seen = set()
        unique_sentences = []
        for sentence in sentences:
            if sentence.lower() not in seen:
                seen.add(sentence.lower())
                unique_sentences.append(sentence)
        return '. '.join(unique_sentences) + ('.' if unique_sentences else '')
