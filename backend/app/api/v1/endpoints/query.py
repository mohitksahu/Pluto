"""
Query API endpoints
"""
import logging
from typing import Dict, Any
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
    """Query response model"""
    query: str
    response: str
    confidence_score: float
    cited_sources: list = []
    processing_time: float = 0.0
    status: str = "success"


@router.post("/", response_model=QueryResponse)
async def query_documents(request: QueryRequest) -> QueryResponse:
    """
    Query the multimodal RAG system

    - **query**: The question to ask
    - **user_id**: Optional user identifier
    """
    try:
        logger.info(f"Processing query: {request.query[:50]}...")

        # Initialize graph state
        initial_state = GraphState(
            query=request.query,
            user_id=request.user_id
        )

        # Run the graph
        final_state = graph.invoke(initial_state)

        # Extract response (handle either dict or GraphState-like object)
        if isinstance(final_state, dict):
            response = final_state.get("generated_response") or "No response generated"
            confidence_score = final_state.get("confidence_score", 0.0)
            cited_sources = final_state.get("cited_sources", []) or []
            processing_time = final_state.get("processing_time", 0.0)
        else:
            # Assume Pydantic model / object
            response = getattr(final_state, "generated_response", None) or "No response generated"
            confidence_score = getattr(final_state, "confidence_score", 0.0)
            cited_sources = getattr(final_state, "cited_sources", []) or []
            processing_time = getattr(final_state, "processing_time", 0.0)

        logger.info(f"Query processed, confidence: {confidence_score:.2f}")

        return QueryResponse(
            query=request.query,
            response=response,
            confidence_score=confidence_score,
            cited_sources=cited_sources,
            processing_time=processing_time
        )

    except Exception as e:
        logger.error(f"Query failed: {e}")
        raise HTTPException(status_code=500, detail=f"Query processing failed: {str(e)}")


@router.get("/health")
async def query_health():
    """Health check for query endpoint"""
    return {"status": "healthy", "service": "query"}
