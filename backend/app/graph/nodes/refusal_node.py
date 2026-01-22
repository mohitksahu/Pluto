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
            query = state.get('query', '')
            logger.info(f"Generating refusal for query: {query[:50]}...")

            # Determine refusal reason with helpful context
            retrieved_docs = state.get('retrieved_documents', [])
            evidence_scores = state.get('evidence_scores', [])
            
            if not retrieved_docs or len(retrieved_docs) == 0:
                # No documents found at all
                reason = f"I cannot answer the question: '{query}'.\n\nReason: No supporting evidence was found in the uploaded documents.\n\nSuggestion: Please ensure relevant files are uploaded and try again."
            elif evidence_scores and all(score < 0.5 for score in evidence_scores):
                # Documents found but all irrelevant (topic mismatch)
                reason = f"I cannot answer the question: '{query}'.\n\nReason: The uploaded documents do not contain information relevant to this question. The available content appears to be about different topics.\n\nSuggestion: Upload documents that specifically address this topic."
            else:
                # Generic insufficient evidence
                reason = f"I cannot answer the question: '{query}'.\n\nReason: Insufficient evidence to provide a confident answer.\n\nSuggestion: Additional or more detailed documents may be needed."

            # Structured refusal response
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
