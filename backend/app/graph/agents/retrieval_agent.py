"""Use the existing scoped three-query dense/BM25 search and MMR ranking."""
from app.retrieval.retrievers.multimodal import search


class RetrievalAgent:
    def execute(self, state):
        hits, queries = search(state["query"], state["user_id"], state["session_id"], state["top_k"],
                               history=state.get("chat_history", []))
        # Keep payloads and scores in the graph, not the 512 floats per vector.
        documents = [{"payload": hit["payload"], "score": hit["score"]} for hit in hits]
        return {"retrieved_documents": documents, "query_variations": queries,
                "agent_history": ["retrieval"]}
