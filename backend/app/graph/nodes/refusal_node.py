"""
Refusal node for the LangGraph workflow
"""
import logging
import json
from typing import Dict, Any
from app.graph.state import GraphState

logger = logging.getLogger(__name__)


class RefusalNode:
    """Node responsible for generating refusal responses in evidence-gated RAG"""

    def __init__(self):
        pass

    async def run(self, state: GraphState) -> GraphState:
        """Generate structured refusal response when evidence is insufficient"""
        try:
            logger.info(f"Generating refusal for query: {state.get('query', '')[:50]}...")

            # Determine refusal reason
            retrieved_docs = state.get('retrieved_documents', [])
            if not retrieved_docs or len(retrieved_docs) == 0:
                reason = "No supporting evidence found in the knowledge base."
            else:
                reason = "Insufficient or irrelevant evidence to answer the query confidently."

            # Structured refusal response (matches LLM JSON format)
            refusal_response = {
                "refusal": True,
                "reason": reason,
                "answer": None,
                "confidence": 0.0,
                "cited_sources": []
            }

            # Set state with refusal message
            state['final_response'] = reason
            state['confidence_score'] = 0.0
            state['cited_sources'] = []
            state['evidence_sufficient'] = False

            logger.info(f"Refusal generated: {reason}")
            return state

        except Exception as e:
            logger.error(f"Refusal generation failed: {e}")
            state['final_response'] = "Unable to process query due to insufficient evidence."
            state['confidence_score'] = 0.0
            state['cited_sources'] = []
            return state
