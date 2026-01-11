"""
LangGraph builder for multimodal RAG workflow
"""
import logging
from typing import Dict, Any, List, Optional
from langgraph.graph import StateGraph
from langgraph.constants import END
from langchain_core.messages import HumanMessage, AIMessage


from app.graph.state import GraphState
from app.graph.nodes.query_analysis_node import QueryAnalysisNode
from app.graph.nodes.retrieval_node import RetrievalNode
from app.graph.nodes.evidence_evaluation_node import EvidenceEvaluationNode
from app.graph.nodes.generation_node import GenerationNode
from app.graph.nodes.refusal_node import RefusalNode

logger = logging.getLogger(__name__)


class GraphBuilder:
    """Builder for the multimodal RAG LangGraph"""

    def __init__(self):
        self.graph: Optional[StateGraph] = None
        self.nodes = {}
        self._initialize_nodes()

    def _initialize_nodes(self):
        """Initialize all graph nodes"""
        self.nodes = {
            "query_analysis": QueryAnalysisNode(),
            "retrieval": RetrievalNode(),
            "evidence_evaluation": EvidenceEvaluationNode(),
            "generation": GenerationNode(),
            "refusal": RefusalNode(),  # Enabled for evidence-gated RAG
        }

    def build_graph(self):
        """Build the complete LangGraph workflow"""
        # Create graph with state
        self.graph = StateGraph(GraphState)

        # Sanity check for type checkers / runtime
        assert self.graph is not None, "StateGraph initialization failed"

        # Add nodes

        # Add nodes (all use async .run method)
        for node_name, node_instance in self.nodes.items():
            self.graph.add_node(node_name, node_instance.run)

        # Define edges
        self._define_edges()

        # Set entry point
        self.graph.set_entry_point("query_analysis")

        # Compile graph
        compiled_graph = self.graph.compile()

        logger.info("LangGraph workflow built successfully")
        return compiled_graph

    def _define_edges(self):
        """Define the edges between nodes"""
        if self.graph is None:
            raise RuntimeError("Graph not initialized; call build_graph() first")

        # query_analysis -> retrieval
        self.graph.add_edge("query_analysis", "retrieval")
        # retrieval -> evidence_evaluation
        self.graph.add_edge("retrieval", "evidence_evaluation")
        # evidence_evaluation -> conditional: generation or refusal
        self.graph.add_conditional_edges(
            "evidence_evaluation",
            self._route_after_evidence,
            {
                "generation": "generation",
                "refusal": "refusal"
            }
        )
        # generation -> end
        self.graph.add_edge("generation", END)
        # refusal -> end
        self.graph.add_edge("refusal", END)


    def _route_after_evidence(self, state: GraphState) -> str:
        """Route after evidence evaluation: generation or refusal (if evidence insufficient)"""
        if not state.get('evidence_sufficient', True):
            return "refusal"  # If you implement a refusal node
        return "generation"

    def get_graph_visualization(self) -> str:
        """Get a text representation of the graph structure"""
        return """
Multimodal RAG Workflow:
1. Retrieval Node -> Check evidence sufficiency
   ├── Sufficient -> Reasoning Node
   └── Insufficient -> Refusal Node

2. Reasoning Node -> Evaluate and generate response
   ├── High confidence -> End
   ├── Needs notification -> Notification Node
   └── Should refuse -> Refusal Node

3. Notification Node -> Send alerts (conflicts, uncertainty)
   └── End

4. Refusal Node -> Generate appropriate refusal
   └── End
"""
