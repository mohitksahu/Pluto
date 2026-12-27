"""
Query API Endpoint - Handle user queries with retrieval and synthesis
"""
from typing import Optional, List
from fastapi import APIRouter, HTTPException
from pydantic import BaseModel, Field, ConfigDict

from app.core.logging_config import get_safe_logger
from app.services.model_manager import ModelUnavailable
from app.graph.evidence import Gate
from app.graph.multi_agent_graph import run_multi_agent_query
from app.services.chat_history import ChatHistoryManager, history_key

logger = get_safe_logger(__name__)
router = APIRouter()

# Initialize components
chat_history = ChatHistoryManager()


class QueryRequest(BaseModel):
    model_config = ConfigDict(str_strip_whitespace=True)
    query: str = Field(min_length=1, max_length=2048)
    session_id: str = Field(min_length=1, max_length=256)
    user_id: str = Field(default="local", min_length=1, max_length=256)
    include_sources: bool = True
    max_results: int = Field(default=10, ge=1, le=10)


class Source(BaseModel):
    number: int
    quotes: list[str]
    file: str
    page: Optional[int] = None
    modality: str
    score: float
    chunk: int


class QueryResponse(BaseModel):
    response: str
    sources: List[Source]
    confidence: float
    has_context: bool
    gate: Gate
    limitations: List[str]
    agent_history: List[str]
    evidence_score: float
    conflict_count: int
    documents_retrieved: int
    has_conflicts: bool = False
    session_id: str


@router.post("/", response_model=QueryResponse)
async def query(request: QueryRequest):
    """
    Process a query against the knowledge base
    
    Returns a grounded response with source citations
    """
    key = history_key(request.user_id, request.session_id)
    try:
        workflow = await run_multi_agent_query(
            query=request.query,
            session_id=request.session_id,
            user_id=request.user_id,
            top_k=request.max_results,
            chat_history=chat_history.get_history(key, limit=5),
            include_sources=request.include_sources,
        )
        result = QueryResponse(
            **workflow["response"],
            session_id=request.session_id,
            agent_history=workflow["agent_history"],
            evidence_score=workflow["evidence_score"],
            documents_retrieved=workflow["documents_retrieved"],
        )
        chat_history.add_turn(
            session_id=key,
            query=request.query,
            response=result.response,
            sources=[source.model_dump() for source in result.sources],
        )
        return result
    except ModelUnavailable:
        raise
    except Exception as exc:
        logger.error(f"Query failed: {exc}")
        raise HTTPException(status_code=500, detail="Query processing failed") from exc


@router.get("/health")
async def health():
    """Health check endpoint"""
    return {"status": "healthy"}