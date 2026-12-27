"""
Session management endpoints
"""
import logging
from fastapi import APIRouter, HTTPException, Header
from pydantic import BaseModel
from app.services.chat_history import history_key

from app.storage.vector_store import VectorStore, session_filter
from app.storage.chat_store import ChatHistoryManager

logger = logging.getLogger(__name__)

router = APIRouter()
vector_store = VectorStore()
chat_history = ChatHistoryManager()


class SessionClearResponse(BaseModel):
    """Response for session clear operation"""
    status: str
    session_id: str
    message: str


@router.delete("/clear", response_model=SessionClearResponse)
async def clear_session(session_id: str = Header(..., alias="X-Session-ID"),
                        user_id: str = Header("local", alias="X-User-ID")):
    """
    Clear all documents and chat history for the current session
    
    - **session_id**: Session to clear (from header)
    """
    try:
        logger.info(f"Clearing session: {session_id}")
        
        # Clear documents from vector store
        result = vector_store.delete_by_session(session_id, user_id)
        if result["status"] != "success":
            raise RuntimeError("Could not delete session vectors")
        
        # Clear chat history
        await chat_history.clear_session(history_key(user_id, session_id))
        
        return SessionClearResponse(
            status="success",
            session_id=session_id,
            message="Session documents and chat history cleared"
        )
        
    except Exception as e:
        logger.error(f"Failed to clear session: {e}")
        raise HTTPException(
            status_code=500,
            detail=f"Failed to clear session: {str(e)}"
        )


@router.get("/info")
async def get_session_info(session_id: str = Header(..., alias="X-Session-ID"),
                        user_id: str = Header("local", alias="X-User-ID")):
    """
    Get information about the current session including chat history
    
    - **session_id**: Session to query (from header)
    """
    try:
        facets = vector_store.qdrant_client.facet(
            collection_name=vector_store.collection_name,
            key="document_topic", facet_filter=session_filter(user_id, session_id), limit=1000, exact=True
        )
        topics = [hit.value for hit in facets.hits]
        
        # Get chat history info
        history_info = await chat_history.get_session_info(history_key(user_id, session_id))
        
        return {
            "session_id": session_id,
            "document_count": len(topics),
            "topics": topics,
            "status": "active",
            "chat_history": {
                "turn_count": history_info.get("turn_count", 0),
                "first_query": history_info.get("first_query"),
                "last_query": history_info.get("last_query"),
                "last_timestamp": history_info.get("last_timestamp")
            }
        }
        
    except Exception as e:
        logger.error(f"Failed to get session info: {e}")
        raise HTTPException(
            status_code=500,
            detail=f"Failed to get session info: {str(e)}"
        )
