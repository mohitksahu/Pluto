"""Vector management is limited to the current tab, including reset and diagnostics."""
from collections import Counter

from fastapi import APIRouter, Header, HTTPException, Query
from qdrant_client import models

from app.core.session import current_session
from app.storage.vector_store import VectorStore, session_filter

router = APIRouter()


@router.delete("/reset")
def reset_vector_store(user_id: str = Header("local", alias="X-User-ID")):
    if VectorStore().delete_by_session(current_session(), user_id)["status"] != "success":
        raise HTTPException(500, "Could not reset session")
    return {"status": "success", "message": "Session embeddings cleared"}


@router.get("/stats")
def stats(user_id: str = Header("local", alias="X-User-ID")):
    store = VectorStore()
    rows = store.records(user_id, fields=["modality"])
    counts = Counter(text=0, image=0, audio=0)
    counts.update(r.payload["modality"] for r in rows)
    return {"total_documents": len(rows), "modalities": counts, "collection": store.collection_name}


@router.post("/cleanup-orphans")
def cleanup_orphans():
    return {"status": "not_implemented", "deleted_count": 0, "deleted_sources": []}


@router.delete("/source/{source_file:path}")
def delete_source(source_file: str, user_id: str = Header("local", alias="X-User-ID")):
    store = VectorStore()
    scope = session_filter(user_id)
    source = models.FieldCondition(key="source", match=models.MatchValue(value=source_file))
    rows = store.records(user_id, conditions=[source], fields=[])
    if not rows:
        raise HTTPException(404, "Source not found")
    scope.must.extend([source, models.HasIdCondition(has_id=[r.id for r in rows])])
    store.qdrant_client.delete(store.collection_name, points_selector=models.FilterSelector(filter=scope),
                               wait=True)
    return {"status": "success", "deleted_count": len(rows)}


@router.get("/debug/images")
def debug_images(user_id: str = Header("local", alias="X-User-ID"), limit: int = Query(20, ge=1, le=100)):
    images = VectorStore().records(user_id, fields=["file_name"], limit=limit, vectors=True,
        conditions=[models.FieldCondition(key="modality", match=models.MatchValue(value="image"))])
    return {"total_images_found": len(images), "images": [
        {"id": str(row.id), "file_name": row.payload.get("file_name"),
         "vectors_present": list(row.vector or {}), "has_image_embedding": "image_embedding" in row.vector,
         "has_text_embedding": "text_embedding" in row.vector}
        for row in images
    ]}
