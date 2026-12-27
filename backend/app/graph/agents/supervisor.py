"""Rule-based routing. Only evidence-bearing requests may reach reasoning."""


class SupervisorAgent:
    def execute(self, state):
        if not all(state.get(key, "").strip() for key in ("query", "user_id", "session_id")):
            return {"agent_history": ["supervisor"], "route": "response",
                    "gate": "refusal", "evidence_score": 0.0}
        return {"agent_history": ["supervisor"], "route": "retrieval"}

    @staticmethod
    def after_validation(state):
        if not state["evidence"] or state["gate"] == "refusal":
            return "response"
        return "reasoning"
