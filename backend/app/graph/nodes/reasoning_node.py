"""
Reasoning node for the LangGraph workflow
"""
import logging
from typing import Dict, Any
from app.graph.state import GraphState
from app.reasoning.llm.llama_client import LlamaClient
from app.reasoning.conflict.detector import ConflictDetector
from app.reasoning.hallucination.refusal_engine import RefusalEngine

logger = logging.getLogger(__name__)


class ReasoningNode:
    """Node responsible for reasoning over evidence and generating responses"""

    def __init__(self):
        self.llm_client = LlamaClient()
        self.conflict_detector = ConflictDetector()
        self.refusal_engine = RefusalEngine()

    def process(self, state: GraphState) -> Dict[str, Any]:
        """Process the reasoning step"""
        try:
            logger.info(f"Starting reasoning for query: {state.query[:50]}...")

            # Check for conflicts
            conflicts_result = self.conflict_detector.detect_conflicts(
                state.query, state.evidence_texts
            )

            state.conflicts = conflicts_result["conflicts"]
            state.consistency_score = conflicts_result["consistency_score"]

            # Check if conflicts require refusal
            if len(state.conflicts) > 0 and state.consistency_score < 0.7:
                state.should_refuse = True
                state.refusal_reason = "conflicting_evidence"
                state.needs_notification = True
                state.notification_type = "conflict"
                logger.info(f"Detected {len(state.conflicts)} conflicts, refusing response")
                return state.dict()

            # Generate response using evidence
            response = self._generate_evidence_based_response(state)

            # Check if response should be refused due to low confidence
            if state.confidence_score < 0.4:
                state.needs_notification = True
                state.notification_type = "uncertainty"

            # Add uncertainty notice if needed
            if state.confidence_score < 0.7:
                uncertainty_notice = self.refusal_engine.generate_uncertainty_notice(state.confidence_score)
                response = f"{response}\n\n{uncertainty_notice}"

            state.generated_response = response
            state.reasoning_trace = ["Evidence evaluated", "Conflicts checked", "Response generated"]

            logger.info(f"Reasoning completed, confidence: {state.confidence_score:.2f}")

            return state.dict()

        except Exception as e:
            logger.error(f"Reasoning failed: {e}")
            state.should_refuse = True
            state.refusal_reason = f"Reasoning error: {str(e)}"
            return state.dict()

    def _generate_evidence_based_response(self, state: GraphState) -> str:
        """Generate response based on evidence"""
        # Combine evidence with citations
        evidence_with_citations = []
        cited_sources = []

        for i, (text, metadata) in enumerate(zip(state.evidence_texts, state.evidence_metadata)):
            citation = f"[Source {i+1}: {metadata.get('source', 'Unknown')}]"
            evidence_with_citations.append(f"{citation} {text}")
            cited_sources.append({
                "index": i + 1,
                "source": metadata.get("source", "Unknown"),
                "modality": metadata.get("modality", "text"),
                "relevance": metadata.get("relevance_score", 0.0)
            })

        combined_evidence = "\n\n".join(evidence_with_citations)

        # Generate response
        response = self.llm_client.generate_with_context(combined_evidence, state.query)

        # Add source citations
        if cited_sources:
            response += "\n\nSources cited:"
            for source in cited_sources:
                response += f"\n- Source {source['index']}: {source['source']} ({source['modality']})"

        state.cited_sources = cited_sources
        return response