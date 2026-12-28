"""Deterministic LangGraph routing checks. No network calls or index writes."""
from unittest.mock import patch

from app.core.session import session_scope
from app.graph.evidence import Answer, Conflict, Evidence, context_for
from app.graph.agents.reasoning_agent import Synthesis, Support
from app.graph.agents.validation_agent import ConflictReport, ValidationAgent
from app.graph.multi_agent_graph import create_multi_agent_graph


def hit(score, content="Blue", modality="text"):
    return {"score": score, "payload": {"user_id": "a", "session_id": "s", "content": content, "source": content,
                                       "modality": modality, "chunk": 0}}


@session_scope("s")
def run():
    graph = create_multi_agent_graph()
    initial = {"query": "What color?", "top_k": 10, "include_sources": True,
               "chat_history": [], "user_id": "a", "session_id": "s"}
    score = ValidationAgent.score
    assert score([hit(0.5, modality="audio")], []) == 0.65
    assert score([hit(0.5), hit(0.3), hit(0.8), hit(0.2)], []) == 0.71
    assert score([hit(0.7)], [1, 2]) == 0.6

    assert score([], []) == 0
    assert score([hit(1.0)] * 10, [1]) == 0.9
    assert score([hit(0.1)], [1, 2, 3]) == 0.0
    assert graph.invoke({**initial, "query": "  "})["agent_history"] == ["supervisor", "response"]
    passages = context_for([hit(0.5, "x" * 512) for _ in range(10)], [])
    assert len(passages) == 10 and sum(len(p["text"]) for p in passages) == 4000

    with patch("app.graph.agents.retrieval_agent.search") as search, patch(
        "app.graph.agents.reasoning_agent.generate",
        return_value=Answer(evidence=[Evidence(source=1, quote="Blue")], uncertain=True)
    ) as model:
        for value, gate in [(0.199, "refusal"), (0.20, "cautious"),
                            (0.399, "cautious"), (0.40, "validated")]:
            search.return_value = ([hit(value)], ["a", "b", "c"])
            model.reset_mock()
            state = graph.invoke(initial)
            assert state["final_response"]["gate"] == gate
            assert model.called == (gate != "refusal")
            assert state["agent_history"].count("response") == 1

        search.return_value = ([hit(0.4), hit(0.4, "Green")], [])
        pair = Conflict(left=Evidence(source=1, quote="Blue"), right=Evidence(source=2, quote="Green"))
        with patch("app.graph.agents.validation_agent.generate",
                   return_value=ConflictReport(conflicts=[
                       pair, Conflict(left=pair.right, right=pair.left),
                       Conflict(left=pair.left, right=Evidence(source=2, quote="invented"))
                   ])):
            state = graph.invoke(initial)
            assert state["evidence_score"] == 0.45
            answer = state["final_response"]
            assert answer["conflict_count"] == 1 and answer["gate"] == "cautious"
            assert "Green [2]" in answer["response"] and "Blue [1]" in answer["response"]
            hidden = graph.invoke({**initial, "include_sources": False})["final_response"]
            assert hidden["sources"] == [] and "[1]" not in hidden["response"]
        search.return_value = ([hit(0.85)], ["first", "second", "third"])
        # Strong retrieval alone must never authorize a fabricated answer.
        model.return_value = Answer(evidence=[Evidence(source=1, quote="Red"),
                                              Evidence(source=10, quote="Blue")], uncertain=False)
        result = graph.invoke(initial)["final_response"]
        assert result["gate"] == "refusal" and not result["sources"] and not result["confidence"]
        verified = Answer(evidence=[Evidence(source=1, quote="Blue")], uncertain=False)
        model.side_effect = [verified, Synthesis(answer="Blue since 1974")]
        result = graph.invoke(initial)["final_response"]
        assert result["response"] == "Blue [1]" and result["sources"][0]["quotes"] == ["Blue"]
        model.side_effect = [verified, Synthesis(answer="The color is blue."), Support(fully_supported=True)]
        history = [{"query": str(i), "response": "prior"} for i in range(7)]
        result = graph.invoke({**initial, "chat_history": history})["final_response"]
        assert result["response"] == "The color is blue. [1]"
        assert len(model.call_args_list[-3].args[1]["history"]) == 5

    print("PASS routing, boundaries, audio, quantity, conflicts and citations")


if __name__ == "__main__":
    run()