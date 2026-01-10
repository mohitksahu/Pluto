"""
Refusal node for the LangGraph workflow
"""
import logging
from typing import Dict, Any
from app.graph.state import GraphState
from app.reasoning.hallucination.refusal_engine import RefusalEngine

logger = logging.getLogger(__name__)


class RefusalNode:
    """Node responsible for generating refusal responses"""

    def __init__(self):
        self.refusal_engine = RefusalEngine()

    def process(self, state: GraphState) -> Dict[str, Any]:
        """Process the refusal step"""
        try:
            logger.info(f"Generating refusal for query: {state.query[:50]}...")

            # Generate appropriate refusal message
            refusal_reason = state.refusal_reason or "insufficient_evidence"
            refusal_message = self.refusal_engine.generate_refusal(
                query=state.query,
                evidence=state.evidence_texts,
                reason=refusal_reason
            )

            state.generated_response = refusal_message

            # Set notification if not already set
            if not state.needs_notification:
                state.needs_notification = True
                state.notification_type = "refusal"

            logger.info(f"Refusal generated: {refusal_reason}")

            return state.dict()

        except Exception as e:
            logger.error(f"Refusal generation failed: {e}")
            state.generated_response = f"I apologize, but I cannot provide an answer to your query due to a system error. Please try again later."
            return state.dict()
