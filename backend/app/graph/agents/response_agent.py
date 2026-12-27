"""Build citations from retrieved metadata rather than generated file names."""


class ResponseAgent:
    def execute(self, state):
        answer = state.get("reasoning_result")
        conflicts = state.get("conflicts", [])
        visible = state["include_sources"]
        limitations = []
        sources = {}
        lines = []
        if answer and state["gate"] != "refusal":
            passages = list(answer.evidence)
            if conflicts:
                limitations.append("Sources disagree. The conflicting statements are shown below.")
                passages = [side for pair in conflicts for side in (pair.left, pair.right)]
            elif state["gate"] == "cautious":
                limitations.append("The retrieved evidence is limited.")
            elif answer.uncertain:
                limitations.append("The available evidence is uncertain.")

            for item in passages:
                hit = state["retrieved_documents"][item.source - 1]
                payload = hit["payload"]
                quote = item.quote.strip()
                if not quote or quote not in payload["content"]:
                    continue
                source = sources.setdefault(item.source, {
                    "number": len(sources) + 1, "file": payload["source"],
                    "page": payload.get("page_number"), "modality": payload["modality"],
                    "score": hit["score"], "chunk": payload["chunk"], "quotes": [],
                })
                if quote not in source["quotes"]:
                    source["quotes"].append(quote)
                    lines.append(quote + (f" [{source['number']}]" if visible else ""))

        if not sources:
            limitations = ["I couldn't find a supported answer in this session's documents."]
        elif state.get("summary") and not limitations:
            citations = " ".join(f"[{s['number']}]" for s in sources.values()) if visible else ""
            lines = [f"{state['summary']} {citations}".strip()]

        result = {
            "response": "\n\n".join(limitations + lines),
            "sources": list(sources.values()) if visible else [],
            "confidence": state["evidence_score"] if sources else 0.0,
            "has_context": bool(sources),
            "has_conflicts": bool(conflicts),
            "limitations": limitations,
            "gate": state["gate"] if sources else "refusal",
            "conflict_count": len(conflicts),
        }
        return {"agent_history": ["response"], "final_response": result}
