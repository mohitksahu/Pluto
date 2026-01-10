"""
Graph state definition for LangGraph workflow
"""
from typing import Dict, Any, List, Optional
from pydantic import BaseModel


class GraphState(BaseModel):
    """State object for the multimodal RAG graph"""

    # Input
    query: str
    user_id: Optional[str] = None

    # Retrieval results
    retrieved_evidence: List[Dict[str, Any]] = []
    evidence_texts: List[str] = []
    evidence_metadata: List[Dict[str, Any]] = []

    # Evaluation results
    relevance_scores: List[float] = []
    sufficiency_assessment: Dict[str, Any] = {}
    conflicts: List[Dict[str, Any]] = []
    consistency_score: float = 1.0

    # Reasoning results
    generated_response: Optional[str] = None
    confidence_score: float = 0.0
    cited_sources: List[Dict[str, Any]] = []
    reasoning_trace: List[str] = []

    # Control flags
    should_refuse: bool = False
    needs_notification: bool = False
    refusal_reason: Optional[str] = None

    # Notification data
    notification_type: Optional[str] = None  # "conflict", "uncertainty", "refusal"
    notification_message: Optional[str] = None

    # Metadata
    processing_time: float = 0.0
    model_used: Optional[str] = None
    timestamp: Optional[str] = None

    class Config:
        arbitrary_types_allowed = True
