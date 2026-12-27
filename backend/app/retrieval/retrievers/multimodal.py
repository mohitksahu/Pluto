"""Scoped dense and sparse retrieval with content deduplication and MMR."""
import re

import numpy as np
from pydantic import BaseModel, Field, StringConstraints
from qdrant_client import models
from rank_bm25 import BM25Plus
from typing import Annotated

from app.config import settings
from app.services.clip_features import score_images
from app.services.ollama_models import embed, generate
from app.storage.vector_store import VectorStore, session_filter


class Expansion(BaseModel):
    paraphrases: list[Annotated[str, StringConstraints(strip_whitespace=True, min_length=1)]] = Field(
        min_length=2, max_length=2
    )


def tokens(text):
    return re.findall(r"\w+", text.casefold())


def expand(question, history):
    expansion = generate(
        "Give exactly two distinct search paraphrases. Preserve names, facts and intent. "
        "Resolve references using earlier questions only when necessary. Do not answer.",
        {"question": question, "recent_questions": [t.get("query", "")[:256] for t in history[-3:]]},
        Expansion, example={"paraphrases": ["First wording", "Second wording"]})
    return [question, *expansion.paraphrases]


def dense_search(store, scope, queries):
    requests = [
        models.QueryRequest(query=vector, using=field, filter=scope,
                            score_threshold=settings.similarity_threshold,
                            limit=settings.mmr_fetch_k, with_payload=False, with_vector=False)
        for vector in embed(queries, query=True)
        for field in store.vector_config
    ]
    # A chunk matching several queries or modalities contributes only its best cosine.
    scores = {}
    for result in store.qdrant_client.query_batch_points(store.collection_name, requests=requests):
        for hit in result.points:
            scores[hit.id] = max(scores.get(hit.id, 0.0), hit.score)
    return scores


def sparse_search(rows, queries):
    corpus = [tokens(row.payload["content"]) for row in rows]
    if not any(corpus):
        return {}
    # Zero delta keeps documents with no matching tokens at exactly zero.
    bm25 = BM25Plus(corpus, delta=0, k1=settings.bm25_k1, b=settings.bm25_b)
    raw = np.max([bm25.get_scores(tokens(q)) for q in queries], axis=0)
    peak = raw.max()
    if peak <= 0:
        return {}
    return {rows[i].id: float(raw[i] / peak)
            for i in np.argsort(-raw)[:settings.mmr_fetch_k] if raw[i] > 0}


def rerank(candidates, limit):
    unique = {}
    for item in sorted(candidates, key=lambda row: row["score"], reverse=True):
        content = " ".join(item["payload"]["content"].casefold().split())
        if content:
            unique.setdefault(content, item)
    pool = list(unique.values())[:settings.mmr_fetch_k]
    result = []

    def mmr(row):
        redundancy = max((np.dot(row["vector"], prev["vector"]) for prev in result), default=0)
        return settings.mmr_lambda * row["score"] - (1 - settings.mmr_lambda) * redundancy

    while pool and len(result) < min(limit, 10):
        result.append(pool.pop(max(range(len(pool)), key=lambda i: mmr(pool[i]))))
    return result


def search(question, user_id, session_id, limit=10, *, history=()):
    store = VectorStore()
    client = store.qdrant_client
    scope = session_filter(user_id, session_id)
    # BM25 statistics and document IDs must come from this user and session only.
    rows = []
    offset = None
    while True:
        points, offset = client.scroll(collection_name=store.collection_name, scroll_filter=scope,
                                       limit=256, offset=offset, with_vectors=False,
                                       with_payload=["content"])
        rows.extend(points)
        if offset is None:
            break
    if not rows:
        return [], []

    queries = expand(question, history)
    dense = dense_search(store, scope, queries)
    sparse = sparse_search(rows, queries)
    weight = settings.bm25_weight
    scores = dense.keys() | sparse.keys()
    if not scores:
        return [], queries

    # Reapply both filters when fetching content, even if IDs changed during inference.
    scope.must.append(models.HasIdCondition(has_id=list(scores)))
    hits, _ = client.scroll(collection_name=store.collection_name, scroll_filter=scope,
                            limit=len(scores), with_payload=True, with_vectors=["text_embedding"])
    score_images(hits, queries, dense)
    return rerank([{"payload": hit.payload,
                    "score": (1 - weight) * dense.get(hit.id, 0) + weight * sparse.get(hit.id, 0),
                    "vector": hit.vector["text_embedding"]} for hit in hits], limit), queries
