"""
Retrieval node for the LangGraph workflow
"""
import logging
from typing import Dict, Any
from app.graph.state import GraphState
from app.retrieval.orchestrator import RetrievalOrchestrator
from app.reasoning.evidence.evidence_evaluator import EvidenceEvaluator

logger = logging.getLogger(__name__)


class RetrievalNode:
    """Node responsible for retrieving relevant evidence"""

    def __init__(self):
        self.retrieval_orchestrator = RetrievalOrchestrator()
        self.evidence_evaluator = EvidenceEvaluator()

    def process(self, state: GraphState) -> Dict[str, Any]:
        """Process the retrieval step"""
        try:
            logger.info(f"Starting retrieval for query: {state.query[:50]}...")

            # Retrieve evidence
            retrieval_results = self.retrieval_orchestrator.retrieve(state.query)

            # Extract evidence texts and metadata
            evidence_texts = []
            evidence_metadata = []

            for result in retrieval_results.get("results", []):
                evidence_texts.append(result.get("content", ""))
                evidence_metadata.append({
                    "source": result.get("source", "unknown"),
                    "modality": result.get("modality", "text"),
                    "relevance_score": result.get("score", 0.0),
                    "metadata": result.get("metadata", {})
                })

            # Evaluate evidence quality
            relevance_evaluations = self.evidence_evaluator.evaluate_relevance(
                state.query, evidence_texts
            )

            sufficiency_assessment = self.evidence_evaluator.check_sufficiency(
                state.query, evidence_texts
            )

            # Check if should refuse
            should_refuse = sufficiency_assessment.get("sufficiency") == "insufficient"
            confidence_score = sum([e["relevance_score"] for e in relevance_evaluations]) / len(relevance_evaluations) if relevance_evaluations else 0.0

            # Update state
            state.retrieved_evidence = retrieval_results.get("results", [])
            state.evidence_texts = evidence_texts
            state.evidence_metadata = evidence_metadata
            state.relevance_scores = [e["relevance_score"] for e in relevance_evaluations]
            state.sufficiency_assessment = sufficiency_assessment
            state.confidence_score = confidence_score
            state.should_refuse = should_refuse

            logger.info(f"Retrieval completed: {len(evidence_texts)} pieces of evidence, confidence: {confidence_score:.2f}")

            return state.dict()

        except Exception as e:
            logger.error(f"Retrieval failed: {e}")
            state.should_refuse = True
            state.refusal_reason = f"Retrieval error: {str(e)}"
            return state.dict()
