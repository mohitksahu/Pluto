"""Select attributed facts and synthesize only from verified passages."""
import re

from pydantic import BaseModel, StrictBool

from app.graph.evidence import Answer
from app.core.session import matches
from app.services.ollama_models import generate


class Synthesis(BaseModel):
    answer: str


class Support(BaseModel):
    fully_supported: StrictBool


def summarize(question: str, passages: list[str]) -> str:
    """Fail back to the verified extracts if a summary adds unsupported details."""
    try:
        draft = generate(
            "Synthesize a direct answer in one sentence using only the quoted facts. "
            "Do not add citations, assumptions or facts from the question.",
            {"question": question, "passages": passages}, Synthesis,
            example={"answer": "One sentence"}).answer.strip()
        # Never let the model invent citation indices or change a date or quantity.
        numbers = set(re.findall(r"\d+(?:\.\d+)?", draft))
        supplied = set(re.findall(r"\d+(?:\.\d+)?", " ".join(passages)))
        if not draft or re.search(r"\[\d+\]", draft) or not numbers <= supplied:
            return ""
        check = generate(
            "Is every factual detail in this answer explicitly supported by the passages, "
            "and does it answer the question? Reject unsupported details, even plausible ones.",
            {"question": question, "passages": passages, "answer": draft}, Support,
            example={"fully_supported": False})
        return draft if check.fully_supported else ""
    except ValueError:
        return ""


class ReasoningAgent:
    def execute(self, state):
        if not all(matches(doc["payload"], doc["payload"].get("chunk_id"), state["user_id"])
                   for doc in state["retrieved_documents"]):
            return {"agent_history": ["reasoning"], "evidence": [], "retrieved_documents": [],
                    "conflicts": [], "gate": "refusal", "evidence_score": 0.0}
        history = [{"question": t.get("query", "")[:256], "answer": t.get("response", "")[:400]}
                   for t in state["chat_history"][-5:]]
        instruction = (
            "Answer by selecting the shortest complete verbatim passages directly answering "
            "the question from the numbered excerpts. Copy exact text without ellipses. "
            "Use history only to resolve references, never as evidence. If the answer is absent, "
            "return an empty evidence list. Mark uncertainty for ambiguous or conflicting evidence.")
        if state["gate"] == "cautious":
            instruction += " Evidence is weak. Only select explicit answers. Never infer missing details."
        if state["conflicts"]:
            instruction += " Show both sides of contradictions. Do not choose a winner."
        data = {"question": state["query"], "history": history, "excerpts": state["evidence"],
                "conflicting_sources": [[p.left.source, p.right.source] for p in state["conflicts"]]}
        answer = generate(instruction, data, Answer,
                          example={"evidence": [{"source": 1, "quote": "exact passage"}],
                                   "uncertain": False})
        verified = [item for item in answer.evidence if item.verified(state["evidence"])]
        uncertain = answer.uncertain or bool(state["conflicts"]) or state["gate"] == "cautious"
        summary = ""
        if verified and not uncertain:
            summary = summarize(state["query"], [item.quote for item in verified])
        return {"agent_history": ["reasoning"], "summary": summary,
                "reasoning_result": Answer(evidence=verified, uncertain=uncertain)}
