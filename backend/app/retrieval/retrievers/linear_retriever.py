"""Session-scoped hybrid search for Pluto's linear synthesis endpoint."""
import re

import numpy as np
from pydantic import BaseModel, Field
from rank_bm25 import BM25Plus

from app.services.linear_models import embed, generate
from app.storage.vector_store import VectorStore, session_filter


class Expansion(BaseModel):
    paraphrases: list[str] = Field(min_length=2, max_length=2)


def tokens(text):
    return re.findall(r"\w+", text.casefold())


def rerank(candidates, limit):
    """Deduplicate repeated content before selecting a diverse subset."""
    unique = {}
    for item in sorted(candidates, key=lambda row: row["score"], reverse=True):
        payload = item["payload"]
        unique.setdefault((payload["modality"], payload["content"].casefold()), item)
    pool = list(unique.values())[:20]
    result = []
    while pool and len(result) < min(limit, 10):
        def mmr(row):
            redundancy = max((np.dot(row["vector"], prev["vector"]) for prev in result), default=0)
            return 0.7 * row["score"] - 0.3 * redundancy

        result.append(pool.pop(max(range(len(pool)), key=lambda i: mmr(pool[i]))))
    return result


def retrieve(question, user_id, session_id, limit=10):
    store = VectorStore()
    client = store.qdrant_client
    name = store.collection_name
    scope = session_filter(user_id, session_id)

    # Build BM25 only over this user's session, including OCR and transcripts.
    rows = []
    offset = None
    while True:
        points, offset = client.scroll(collection_name=name, scroll_filter=scope,
                                       limit=256, offset=offset, with_vectors=False,
                                       with_payload=["content"])
        rows.extend(points)
        if offset is None:
            break
    if not rows:
        return []

    expansion = generate(
        "Give exactly two distinct search paraphrases. Preserve names, facts and intent. "
        "Do not answer the question.", {"question": question}, Expansion,
        example={"paraphrases": ["First wording", "Second wording"]})
    queries = [question, *expansion.paraphrases]
    dense = {}
    for vector in embed(queries, query=True):
        for field in ("text_embedding", "image_embedding", "audio_embedding"):
            hits = client.query_points(collection_name=name, query=vector, using=field,
                                       query_filter=scope, score_threshold=0.35, limit=20,
                                       with_payload=False).points
            for hit in hits:
                dense[hit.id] = max(dense.get(hit.id, 0), hit.score)

    corpus = [tokens(row.payload["content"]) for row in rows]
    sparse = {}
    if any(corpus):
        bm25 = BM25Plus(corpus, delta=0)
        raw = np.max([bm25.get_scores(tokens(q)) for q in queries], axis=0)
        if raw.max() > 0:
            sparse = {rows[i].id: float(raw[i] / raw.max())
                      for i in np.argsort(-raw)[:20] if raw[i] > 0}
    scores = {key: 0.7 * dense.get(key, 0) + 0.3 * sparse.get(key, 0)
              for key in dense.keys() | sparse.keys()}
    if not scores:
        return []
    # Only fetch vectors for IDs returned by the scoped searches.
    hits = client.retrieve(collection_name=name, ids=list(scores), with_payload=True,
                           with_vectors=["text_embedding"])
    return rerank([{"payload": hit.payload, "score": scores[hit.id],
                    "vector": hit.vector["text_embedding"]} for hit in hits], limit)
