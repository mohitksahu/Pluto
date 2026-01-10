from app.reasoning.evidence.evidence_evaluator import evaluate_evidence
from app.graph.state import GraphState

class EvidenceEvaluationNode:
    """Node C: The Judge (Evidence Evaluation)"""
    async def run(self, state: GraphState) -> GraphState:
        # Score the retrieved documents
        score = await evaluate_evidence(state['retrieved_documents'])
        state['confidence_score'] = score
        # Optionally, set a flag for conditional routing
        state['evidence_sufficient'] = score > 0.5  # Example threshold
        return state
