"""Optional CLIP evidence for images, kept separate from the Gemma vector space."""
import base64

import numpy as np

from app.config import settings
from app.services.model_manager import ModelUnavailable, Priority, manager


def normalized(matrix):
    vectors = np.asarray(matrix, dtype=np.float32)
    return vectors / np.maximum(np.linalg.norm(vectors, axis=1, keepdims=True), 1e-9)


def image_feature(png):
    if not settings.clip_enabled:
        return None
    try:
        vectors = manager.run("clip_vision", Priority.BULK, [base64.b64encode(png).decode()])
    except ModelUnavailable:
        # The mandatory Gemma image vector still provides dense retrieval.
        return None
    # Optional compact payload lets existing collections work without reindexing.
    return base64.b64encode(normalized(vectors)[0].astype("<f2").tobytes()).decode()


def score_images(hits, queries, dense):
    candidates = [(hit.id, hit.payload.pop("clip_vit_b32", None)) for hit in hits]
    if not settings.clip_enabled or not any(data for _, data in candidates):
        return
    try:
        texts = normalized(manager.run("clip_text", Priority.QUERY, queries))
    except ModelUnavailable:
        return
    for key, data in candidates:
        if data:
            features = np.frombuffer(base64.b64decode(data), dtype="<f2")
            score = float(np.max(texts @ features))
            if score >= settings.similarity_threshold:
                dense[key] = max(dense.get(key, 0), score)
