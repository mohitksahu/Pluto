"""
Query API endpoints
"""
import logging
from typing import Dict, Any, List
from fastapi import APIRouter, HTTPException
from pydantic import BaseModel

from app.graph.graph_builder import GraphBuilder
from app.graph.state import GraphState

logger = logging.getLogger(__name__)

router = APIRouter()

# Initialize graph
graph_builder = GraphBuilder()
graph = graph_builder.build_graph()


class QueryRequest(BaseModel):
    """Query request model"""
    query: str
    user_id: str = "default_user"


class QueryResponse(BaseModel):
    """Query response model - Backend assembles ALL structure"""
    query: str
    answer: str  # Plain text from LLaMA
    confidence: int  # Overall confidence (0-100)
    confidence_per_source: Dict[str, int] = {}  # FIX 1.2: Per-source confidence (deduplicated)
    sources: List[str] = []  # FIX 1.3: List of unique source filenames
    conflicts_detected: bool = False
    processing_time: float = 0.0
    status: str = "success"
    # Chakravyuh 1.0 agentic workflow fields
    evidence_grade: float = 0.0  # Average relevance score (0-1)
    conflicts: List[str] = []  # List of conflict descriptions


@router.post("/", response_model=QueryResponse)
async def query_documents(request: QueryRequest) -> QueryResponse:
    """
    Query the multimodal RAG system

    - **query**: The question to ask
    - **user_id**: Optional user identifier
    """
    try:
        logger.info(f"Processing query: {request.query[:50]}...")

        # Initialize graph state (dict for TypedDict)
        initial_state = {"query": request.query}

        # Run the async graph
        final_state = await graph.ainvoke(initial_state)

        # FIX 6: BACKEND ASSEMBLES STABLE JSON RESPONSE
        # LLaMA only provides plain text answer - NEVER return raw LLM output
        plain_text_answer = final_state.get("final_response") or "I don't have enough information to answer this question."
        
        # FIX 1.2: Calculate per-source confidence (DEDUPLICATE AT SOURCE LEVEL)
        retrieved_docs = final_state.get("retrieved_documents", [])
        
        # Aggregate scores by source_file (not by chunk)
        source_scores = {}  # source_file -> list of scores
        
        for doc in retrieved_docs:
            metadata = doc.get('metadata', {})
            source_file = metadata.get('source_file') or metadata.get('file_name', 'unknown')
            
            # Extract filename from path if needed
            if isinstance(source_file, str) and ('/' in source_file or '\\\\' in source_file):
                source_file = source_file.replace('\\\\', '/').split('/')[-1]
            
            score = doc.get('score', 0)
            if source_file not in source_scores:
                source_scores[source_file] = []
            source_scores[source_file].append(score)
        
        # FIX 1.2: One source -> one confidence value
        confidence_per_source = {
            source: round(sum(scores) / len(scores) * 100)
            for source, scores in source_scores.items()
        }
        
        # Global confidence: average across all sources
        all_scores = [score for scores in source_scores.values() for score in scores]
        global_confidence = round(sum(all_scores) / len(all_scores) * 100) if all_scores else 0
        
        # FIX 1.3: Sources list (unique source filenames only - NO chunk data)
        unique_sources = list(confidence_per_source.keys())
        
        # Chakravyuh 1.0: Get agentic workflow fields from state
        evidence_scores = final_state.get("evidence_scores", [])
        conflicts = final_state.get("conflicts", [])
        is_conflicting = final_state.get("is_conflicting", False)
        
        # Average evidence grade (0-1 scale)
        evidence_grade = sum(evidence_scores) / len(evidence_scores) if evidence_scores else 0.0
        
        processing_time = final_state.get("processing_time", 0.0)

        logger.info(f"Query processed, global confidence: {global_confidence}%, unique sources: {len(unique_sources)}")
        logger.info(f"Evidence grade: {evidence_grade:.3f}, Conflicts: {len(conflicts)}, Is conflicting: {is_conflicting}")
        logger.info(f"Per-source confidence: {confidence_per_source}")

        return QueryResponse(
            query=request.query,
            answer=plain_text_answer,
            confidence=global_confidence,
            confidence_per_source=confidence_per_source,
            sources=unique_sources,  # FIX 1.3: List of unique filenames only
            conflicts_detected=is_conflicting,  # Use agentic workflow flag
            processing_time=processing_time,
            evidence_grade=evidence_grade,  # New field for frontend
            conflicts=conflicts  # New field: list of conflict descriptions
        )

    except Exception as e:
        logger.error(f"Query failed: {e}")
        raise HTTPException(status_code=500, detail=f"Query processing failed: {str(e)}")


@router.get("/health")
async def query_health():
    """Health check for query endpoint"""
    return {"status": "healthy", "service": "query"}
