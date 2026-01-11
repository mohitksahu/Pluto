from app.reasoning.evidence.evidence_evaluator import evaluate_evidence
from app.graph.state import GraphState
import logging

logger = logging.getLogger(__name__)

class EvidenceEvaluationNode:
    """Node C: The Judge (Evidence Evaluation)"""
    async def run(self, state: GraphState) -> GraphState:
        retrieved_docs = state.get('retrieved_documents', [])
        
        # Log retrieval results for debugging
        logger.info(f"[EVIDENCE] Evaluating {len(retrieved_docs)} retrieved documents")
        if retrieved_docs:
            for i, doc in enumerate(retrieved_docs[:3]):  # Log first 3
                logger.info(f"  Doc {i+1}: score={doc.get('score', 0):.3f}, modality={doc.get('modality')}, content={doc.get('content', '')[:80]}...")
        else:
            logger.warning("[EVIDENCE] No documents retrieved!")
        
        # Score the retrieved documents
        score = await evaluate_evidence(retrieved_docs)
        state['confidence_score'] = score
        
        # Lower threshold to 0.3 for better recall (was 0.5)
        # This allows more evidence to pass through for LLM evaluation
        state['evidence_sufficient'] = score > 0.3 and len(retrieved_docs) > 0
        
        logger.info(f"[EVIDENCE] Evidence evaluation: score={score:.3f}, sufficient={state['evidence_sufficient']}")
        return state
