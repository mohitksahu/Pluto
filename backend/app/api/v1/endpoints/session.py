"""History and session metadata use the same scope as the query pipeline."""
from fastapi import APIRouter, Header, HTTPException, Query

from app.core.session import current_session
from app.services.chat_history import ChatHistoryManager, history_key
from app.storage.vector_store import VectorStore

router = APIRouter()


@router.delete("/clear")
def clear_session(user_id: str = Header("local", alias="X-User-ID"),
                  clear_documents: bool = True, clear_chat_history: bool = True):
    sid = current_session()
    if clear_documents:
        result = VectorStore().delete_by_session(sid, user_id)
        if result["status"] != "success":
            raise HTTPException(500, "Could not clear session")
    if clear_chat_history:
        ChatHistoryManager().clear_session(history_key(user_id, sid))
    return {"status": "success", "session_id": sid, "message": "Session cleared"}


@router.get("/history")
def history(user_id: str = Header("local", alias="X-User-ID"),
            limit: int = Query(50, ge=1, le=500)):
    return ChatHistoryManager().get_history(history_key(user_id, current_session()), limit=limit)


@router.get("/info")
def session_info(user_id: str = Header("local", alias="X-User-ID")):
    sid = current_session()
    rows = VectorStore().records(user_id, fields=["document_topic", "document_id", "file_name"])
    topics = sorted({r.payload["document_topic"] for r in rows if r.payload.get("document_topic")})
    documents = {r.payload.get("document_id") or r.payload.get("file_name") for r in rows}
    turns = ChatHistoryManager().get_history(history_key(user_id, sid), limit=0)
    return {
        "session_id": sid, "document_count": len(documents), "topics": topics, "status": "active",
        "chat_history": {
            "turn_count": len(turns),
            "first_query": turns[0]["query"] if turns else None,
            "last_query": turns[-1]["query"] if turns else None,
            "last_timestamp": turns[-1]["timestamp"] if turns else None,
        }
    }
