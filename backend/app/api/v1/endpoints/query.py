"""
Query API endpoints
"""
import logging
from typing import Dict, Any, List, Optional
from fastapi import APIRouter, HTTPException, Header
from pydantic import BaseModel
from fastapi.responses import StreamingResponse
import json

from app.graph.graph_builder import GraphBuilder
from app.graph.state import GraphState
from app.storage.chat_store import ChatHistoryManager

logger = logging.getLogger(__name__)

router = APIRouter()

# Initialize graph
graph_builder = GraphBuilder()
graph = graph_builder.build_graph()

# Initialize chat history manager
chat_history = ChatHistoryManager()


class QueryRequest(BaseModel):
    """Query request model"""
    query: str
    user_id: str = "default_user"


class CitedSource(BaseModel):
    """Individual cited source with multimodal metadata"""
    modality: str = "text"           # "text" | "image" | "audio"
    content: str = ""                # Chunk text or URL
    score: float = 0.0               # Relevance score 0-1
    filename: str = "Unknown"        # Source filename
    page: Optional[int] = None       # Page number (PDFs)
    timestamp: Optional[str] = None  # ISO timestamp


class QueryResponse(BaseModel):
    """Query response model - Frontend-compatible structure"""
    query: str
    response: str                    # Changed from "answer" to match frontend
    refusal: Optional[str] = None    # Refusal message for transparent rejection
    confidence_score: float          # Changed from "confidence" (0-1 scale)
    cited_sources: List[CitedSource] # Full evidence objects for frontend rendering
    sources: List[str] = []          # Unique filenames (backward compatibility)
    conflicts: List[str] = []        # Conflict descriptions for yellow warning box
    conflicts_detected: bool = False
    processing_time: float = 0.0
    status: str = "success"          # "success" | "refused"
    # Optional Chakravyuh fields
    assumptions: List[str] = []      # Transparency: assumptions made during reasoning
    evidence_grade: float = 0.0      # Average relevance score (0-1)
    confidence_per_source: Dict[str, float] = {}  # Per-source confidence (0-1)


@router.post("/", response_model=QueryResponse)
async def query_documents(
    request: QueryRequest,
    session_id: str = Header("default", alias="X-Session-ID")  # ADD THIS LINE
) -> QueryResponse:
    """
    Query the multimodal RAG system

    - **query**: The question to ask
    - **user_id**: Optional user identifier
    """
    try:
        logger.info(f"Processing query: {request.query[:50]}... [session={session_id}]")

        # Load conversation history for context
        conversation_history = await chat_history.get_history(session_id, max_turns=5)
        logger.info(f"Loaded {len(conversation_history)} previous turns for session {session_id}")

        # Initialize graph state (dict for TypedDict)
        initial_state = {
            "query": request.query,
            "session_id": session_id,
            "conversation_history": conversation_history
        }

        # Run the async graph
        final_state = await graph.ainvoke(initial_state)

        # Check for refusal (out-of-scope or insufficient evidence)
        refusal_message = None
        response_status = "success"
        
        if final_state.get("status") == "refused" or not final_state.get("is_allowed", True):
            refusal_message = final_state.get("final_response", "Unable to answer this query.")
            response_status = "refused"
            
            return QueryResponse(
                query=request.query,
                response="",
                refusal=refusal_message,
                confidence_score=0.0,
                cited_sources=[],
                sources=[],
                conflicts=[],
                conflicts_detected=False,
                processing_time=final_state.get("processing_time", 0.0),
                status=response_status,
                assumptions=[],
                evidence_grade=0.0,
                confidence_per_source={}
            )
        
        # SUCCESS PATH: Build cited_sources from retrieved_documents
        plain_text_answer = final_state.get("final_response") or "I don't have enough information to answer this question."
        retrieved_docs = final_state.get("retrieved_documents", [])
        
        # Build cited_sources array for frontend evidence panel
        cited_sources = []
        source_scores = {}  # For per-source confidence aggregation
        
        for doc in retrieved_docs:
            metadata = doc.get('metadata', {})
            
            # Extract filename from path (handle Windows and Unix paths)
            source_file = metadata.get('source_file') or metadata.get('file_name', 'Unknown')
            if isinstance(source_file, str):
                # Normalize path separators (handle both \ and /)
                source_file = source_file.replace('\\', '/').replace('\\', '/')
                # Extract just the filename
                if '/' in source_file:
                    source_file = source_file.split('/')[-1]
            else:
                source_file = 'Unknown'
            
            # Get modality
            modality = metadata.get('modality', 'text')
            
            # Get score (0-1 scale)
            score = doc.get('score', 0.0)
            if score > 1.0:  # Normalize if needed
                score = score / 100.0
            
            # Aggregate scores by source
            if source_file not in source_scores:
                source_scores[source_file] = []
            source_scores[source_file].append(score)
            
            # Create CitedSource object
            cited_sources.append(CitedSource(
                modality=modality,
                content=doc.get('content', '')[:500],  # First 500 chars for preview
                score=score,
                filename=source_file,
                page=metadata.get('page_number'),
                timestamp=metadata.get('timestamp')
            ))
        
        # Calculate confidence scores (0-1 scale)
        confidence_per_source = {
            source: sum(scores) / len(scores)
            for source, scores in source_scores.items()
        }
        
        # Global confidence: average across all evidence
        evidence_scores = final_state.get("evidence_scores", [])
        global_confidence = sum(evidence_scores) / len(evidence_scores) if evidence_scores else 0.0
        
        # Unique source filenames
        unique_sources = list(source_scores.keys())
        
        # Chakravyuh fields
        conflicts = final_state.get("conflicts", [])
        is_conflicting = final_state.get("is_conflicting", False)
        assumptions = final_state.get("assumptions", [])
        processing_time = final_state.get("processing_time", 0.0)

        logger.info(f"Query processed, confidence: {global_confidence:.3f}, unique sources: {len(unique_sources)}")
        logger.info(f"Evidence grade: {global_confidence:.3f}, Conflicts: {len(conflicts)}, Is conflicting: {is_conflicting}")
        logger.info(f"Per-source confidence: {confidence_per_source}")

        # Save conversation turn to history
        await chat_history.save_turn(
            session_id=session_id,
            user_query=request.query,
            system_response=plain_text_answer,
            cited_sources=unique_sources,
            confidence_score=global_confidence,
            is_conflicting=is_conflicting,
            conflicts=conflicts
        )
        logger.info(f"Saved conversation turn for session {session_id}")

        return QueryResponse(
            query=request.query,
            response=plain_text_answer,
            refusal=None,
            confidence_score=global_confidence,
            cited_sources=cited_sources,
            sources=unique_sources,
            conflicts=conflicts,
            conflicts_detected=is_conflicting,
            processing_time=processing_time,
            status=response_status,
            assumptions=assumptions,
            evidence_grade=global_confidence,
            confidence_per_source=confidence_per_source
        )

    except Exception as e:
        logger.error(f"Query failed: {e}")
        raise HTTPException(status_code=500, detail=f"Query processing failed: {str(e)}")


@router.get("/health")
async def query_health():
    """Health check for query endpoint"""
    return {"status": "healthy", "service": "query"}


@router.post("/stream")
async def query_stream(
    request: QueryRequest,
    session_id: str = Header("default", alias="X-Session-ID")
):
    """Stream response chunks for better UX with long queries"""
    
    async def generate():
        # Load history
        conversation_history = await chat_history.get_history(session_id, max_turns=5)
        
        # Initialize state
        initial_state = {
            "query": request.query,
            "session_id": session_id,
            "conversation_history": conversation_history
        }
        
        # Stream progress updates
        yield json.dumps({"event": "started", "message": "Processing query..."}) + "\n"
        
        # Run graph
        final_state = await graph.ainvoke(initial_state)
        
        # Stream retrieval results
        retrieved_docs = final_state.get("retrieved_documents", [])
        yield json.dumps({
            "event": "retrieved",
            "count": len(retrieved_docs),
            "documents": [{"id": d['id'], "score": d['score']} for d in retrieved_docs]
        }) + "\n"
        
        # Stream final response
        response = final_state.get("final_response", "")
        yield json.dumps({
            "event": "complete",
            "response": response,
            "confidence": final_state.get("evidence_score", 0.0)
        }) + "\n"
    
    return StreamingResponse(generate(), media_type="application/x-ndjson")
