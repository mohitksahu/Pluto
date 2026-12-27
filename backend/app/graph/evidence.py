"""Numbered evidence shared by validation, reasoning and response."""
from typing import Literal, TypedDict

from pydantic import BaseModel, Field

Gate = Literal["refusal", "cautious", "validated"]
CONTEXT_CHARS = 4000


class Excerpt(TypedDict):
    source: int
    text: str


class Evidence(BaseModel):
    source: int
    quote: str = Field(min_length=1)

    def verified(self, excerpts: list[Excerpt]) -> bool:
        index = self.source - 1
        return (0 <= index < len(excerpts) and bool(self.quote.strip())
                and self.quote in excerpts[index]["text"])


class Answer(BaseModel):
    evidence: list[Evidence] = Field(max_length=5)
    uncertain: bool


class Conflict(BaseModel):
    left: Evidence
    right: Evidence


def context_for(documents: list[dict], conflicts: list[Conflict]) -> list[Excerpt]:
    """Fit every ranked source in the budget, retaining short passages in full."""
    texts = [item["payload"]["content"] for item in documents]
    anchors = {side.source: side.quote for pair in conflicts for side in (pair.left, pair.right)}
    available = CONTEXT_CHARS
    lengths = [0] * len(texts)
    for rank, index in enumerate(sorted(range(len(texts)), key=lambda i: len(texts[i]))):
        lengths[index] = min(len(texts[index]), available // (len(texts) - rank))
        available -= lengths[index]

    excerpts = []
    for number, (text, size) in enumerate(zip(texts, lengths), 1):
        anchor = anchors.get(number, "")
        start = max(0, text.find(anchor) - max(0, size - len(anchor)) // 2)
        start = min(start, len(text) - size)
        excerpts.append({"source": number, "text": text[start:start + size]})
    return excerpts
