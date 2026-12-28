"""Score the full MMR result set before building a bounded reasoning context."""
from pydantic import BaseModel

from app.config import settings
from app.core.session import matches
from app.graph.evidence import Conflict, Excerpt, Gate, context_for
from app.services.ollama_models import generate


class ConflictReport(BaseModel):
    conflicts: list[Conflict]


def detect_conflicts(query: str, excerpts: list[Excerpt]) -> list[Conflict]:
    if len(excerpts) < 2:
        return []
    report = generate(
        "Find direct contradictions relevant to the question about the SAME entity, fact and time. "
        "Different subjects, omissions and extra details are not contradictions. Return an empty "
        "conflicts list if none. Quote each incompatible statement exactly with its source number.",
        {"question": query, "excerpts": excerpts}, ConflictReport,
        example={"conflicts": [{"left": {"source": 1, "quote": "first statement"},
                                "right": {"source": 2, "quote": "opposing statement"}}]})
    verified = {}
    for pair in report.conflicts:
        left, right = pair.left, pair.right
        if not left.verified(excerpts) or not right.verified(excerpts):
            continue
        if left.source == right.source or left.quote.strip().casefold() == right.quote.strip().casefold():
            continue
        # A reversed pair is the same conflict, not a second penalty.
        key = tuple(sorted((left.source, right.source)))
        verified.setdefault(key, pair)
    return list(verified.values())


def gate_for(score: float) -> Gate:
    if score < settings.refusal_threshold:
        return "refusal"
    if score < settings.confidence_threshold:
        return "cautious"
    return "validated"


class ValidationAgent:
    @staticmethod
    def score(documents: list[dict], conflicts: list[Conflict]) -> float:
        """Chakravyuh averages one or two hits and caps the quantity bonus at 0.15."""
        if not documents:
            return 0.0
        scores = []
        for doc in documents:
            boost = 1.1 if doc["payload"]["modality"] == "audio" else 1.0
            scores.append(min(1.0, doc["score"] * boost))
        scores.sort(reverse=True)
        if len(scores) >= 3:
            base = sum(w * s for w, s in zip((0.4, 0.3, 0.3), scores))
        else:
            base = sum(scores) / len(scores)
        bonus = min(0.15, len(scores) / 10)
        return round(max(0.0, min(1.0, base + bonus) - 0.1 * len(conflicts)), 8)

    def execute(self, state):
        documents = [doc for doc in state["retrieved_documents"]
                     if matches(doc.get("payload"), doc.get("payload", {}).get("chunk_id"), state["user_id"])]
        excerpts = [{"source": i, "text": doc["payload"]["content"]}
                    for i, doc in enumerate(documents, 1)]
        conflicts = detect_conflicts(state["query"], excerpts)
        score = self.score(documents, conflicts)
        return {"agent_history": ["validation"], "evidence_score": score,
                "retrieved_documents": documents,
                "evidence": context_for(documents, conflicts), "conflicts": conflicts,
                "gate": gate_for(score) if documents else "refusal"}
