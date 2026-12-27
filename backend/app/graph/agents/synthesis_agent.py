"""The standalone synthesis endpoint. No graph execution or delegation."""
from pydantic import BaseModel, Field

from app.retrieval.retrievers.linear_retriever import retrieve
from app.services.linear_models import generate


class Evidence(BaseModel):
    source: int
    quote: str = Field(min_length=1)


class Answer(BaseModel):
    evidence: list[Evidence] = Field(max_length=5)
    uncertain: bool


def context_for(hits):
    excerpts = []
    remaining = 4000
    for hit in hits:
        content = hit["payload"]["content"][:remaining]
        if not content:
            break
        excerpts.append({"source": len(excerpts) + 1, "text": content})
        remaining -= len(content)
    return excerpts


class SynthesisAgent:
    def synthesize(self, query, session_id, chat_history=None, include_sources=True,
                   user_id="local", max_results=10):
        hits = retrieve(query, user_id, session_id, max_results)
        excerpts = context_for(hits)
        refusal = {"response": "I couldn't find a supported answer in this session's documents.",
                   "sources": [], "confidence": 0.0, "has_context": False}
        if not excerpts:
            return refusal
        history = [{"question": turn.get("query", "")[:256],
                    "answer": turn.get("response", "")[:400]} for turn in (chat_history or [])[-5:]]
        answer = generate(
            "Answer by selecting the shortest complete verbatim passages directly answering "
            "the question from the numbered excerpts. Copy exact text without ellipses. "
            "Use history only to resolve references, never as evidence. If the answer is absent, "
            "return an empty evidence list. Mark uncertainty for ambiguous or conflicting evidence.",
            {"question": query, "history": history, "excerpts": excerpts}, Answer,
            example={"evidence": [{"source": 1, "quote": "exact passage"}], "uncertain": False})
        # Render only verified quotes. Never publish invented source IDs or generated claims.
        sources, lines = [], []
        for item in answer.evidence:
            index = item.source - 1
            quote = item.quote.strip()
            if not 0 <= index < len(excerpts) or not quote or quote not in excerpts[index]["text"]:
                continue
            hit = hits[index]
            payload = hit["payload"]
            source = {"file": payload["source"], "page": payload.get("page_number"),
                      "modality": payload["modality"], "score": hit["score"],
                      "chunk": payload["chunk"]}
            if source not in sources:
                sources.append(source)
            line = quote + (f" [{sources.index(source) + 1}]" if include_sources else "")
            if line not in lines:
                lines.append(line)
        if not sources:
            return refusal
        if answer.uncertain:
            lines.insert(0, "The available evidence is uncertain.")
        return {"response": "\n\n".join(lines), "sources": sources if include_sources else [],
                "confidence": min(1.0, max(s["score"] for s in sources)), "has_context": True}
