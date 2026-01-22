from typing import TypedDict, List, Dict, Annotated, Optional
import operator

class GraphState(TypedDict, total=False):
    query: str                       # User's original input
    expanded_queries: List[str]      # Queries from Multi-Query Generator
    retrieved_documents: List[Dict]  # Aggregated results from Chroma
    final_response: str              # Final answer from Llama 3.1
    confidence_score: float          # Score from confidence_scorer.py
    is_hallucination: bool           # Result from hallucination/detector.py
    cited_sources: List[Dict]        # Sources cited in response
    evidence_sufficient: bool        # Whether evidence is sufficient
    
    # Query analysis (for visual/audio/text intent detection)
    query_intent: str                # Intent classification (visual_attribute, audio_content, etc.)
    required_modalities: List[str]   # Required modalities based on intent (image, audio, text)

    # Agentic workflow fields (Chakravyuh 1.0 compliance)
    evidence_scores: List[float]     # Relevance score (0-1) for each retrieved chunk
    conflicts: List[str]             # Descriptions of detected contradictions between sources
    is_conflicting: bool             # Flag indicating if contradictions exist
    is_sufficient: bool              # Flag to trigger refusal vs generation (based on evidence quality)

    # Metadata
    processing_time: float
    model_used: Optional[str]
    timestamp: Optional[str]
