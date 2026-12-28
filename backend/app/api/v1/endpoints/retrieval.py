"""Read-only tab-scoped views over the existing retriever and upload metadata."""
from fastapi import APIRouter, Header, HTTPException
from qdrant_client import models

from app.api.v1.endpoints.query import QueryRequest
from app.core.session import current_session, matches
from app.retrieval.retrievers.multimodal import search
from app.storage.vector_store import VectorStore

router = APIRouter()


@router.post("/retrieval/search")
def search_documents(request: QueryRequest):
    hits, _ = search(request.query, request.user_id, current_session(), request.max_results)
    return [
        {"id": hit["payload"]["chunk_id"], "document_id": hit["payload"].get("document_id"),
         "source": hit["payload"]["source"], "content": hit["payload"]["content"],
         "score": hit["score"], "modality": hit["payload"]["modality"]}
        for hit in hits if matches(hit["payload"], hit["payload"].get("chunk_id"), request.user_id)
    ]


@router.get("/files")
def files(user_id: str = Header("local", alias="X-User-ID")):
    rows = VectorStore().records(user_id, fields=["document_id", "source", "created_at", "chunk_id"])
    found = {}
    for row in rows:
        payload = row.payload
        key = payload.get("document_id") or payload.get("chunk_id")
        if key:
            entry = found.setdefault(key, {"document_id": key, "name": payload["source"],
                                          "created_at": payload.get("created_at"), "chunks": 0})
            entry["chunks"] += 1
    return list(found.values())


@router.get("/documents/{doc_id}")
def document(doc_id: str, user_id: str = Header("local", alias="X-User-ID")):
    selector = models.Filter(should=[
        models.FieldCondition(key=key, match=models.MatchValue(value=doc_id))
        for key in ("document_id", "chunk_id")
    ])
    rows = VectorStore().records(user_id, conditions=[selector],
                                 fields=["source", "chunk_id", "chunk", "content", "modality"])
    if not rows:
        raise HTTPException(404, "Document not found")
    return {"id": doc_id, "source": rows[0].payload["source"], "chunks": [
        {"id": row.payload["chunk_id"], "content": row.payload["content"],
         "modality": row.payload["modality"]}
        for row in sorted(rows, key=lambda r: r.payload["chunk"])
    ]}
