"""Five-agent LangGraph. Each invocation owns its evidence and execution history."""
import operator
from functools import lru_cache
from typing import Annotated, Literal, TypedDict

from langgraph.graph import END, StateGraph
from app.services.model_manager import manager
from app.core.session import current_session

from .agents import (SupervisorAgent, RetrievalAgent, ValidationAgent,
                     ReasoningAgent, ResponseAgent)
from .evidence import Answer, Conflict, Excerpt, Gate


class AgentState(TypedDict, total=False):
    query: str
    user_id: str
    session_id: str
    top_k: int
    include_sources: bool
    chat_history: list
    route: Literal["retrieval", "response"]
    query_variations: list[str]
    retrieved_documents: list[dict]
    evidence: list[Excerpt]
    evidence_score: float
    conflicts: list[Conflict]
    gate: Gate
    reasoning_result: Answer
    summary: str
    agent_history: Annotated[list[str], operator.add]
    final_response: dict


def create_multi_agent_graph():
    supervisor = SupervisorAgent()
    graph = StateGraph(AgentState)
    graph.add_node("supervisor", supervisor.execute)
    graph.add_node("retrieval", RetrievalAgent().execute)
    graph.add_node("validation", ValidationAgent().execute)
    graph.add_node("reasoning", ReasoningAgent().execute)
    graph.add_node("response", ResponseAgent().execute)
    graph.set_entry_point("supervisor")
    graph.add_conditional_edges("supervisor", lambda state: state["route"], ["retrieval", "response"])
    graph.add_edge("retrieval", "validation")
    graph.add_conditional_edges("validation", supervisor.after_validation, ["reasoning", "response"])
    graph.add_edge("reasoning", "response")
    graph.add_edge("response", END)
    return graph.compile()


@lru_cache(maxsize=1)
def get_multi_agent_graph():
    return create_multi_agent_graph()


async def run_multi_agent_query(query: str, session_id: str, top_k: int = 10,
                                *, user_id="local", chat_history=None, include_sources=True):
    if session_id != current_session():
        raise ValueError("Session mismatch")
    with manager.conversation():
        state = await get_multi_agent_graph().ainvoke({
            "query": query, "session_id": session_id, "top_k": top_k,
            "user_id": user_id, "chat_history": chat_history or [], "include_sources": include_sources,
        })
    return {"success": True, "response": state["final_response"],
            "evidence_score": state.get("evidence_score", 0.0),
            "agent_history": state["agent_history"],
            "documents_retrieved": len(state.get("retrieved_documents", []))}
