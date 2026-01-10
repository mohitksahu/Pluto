"""
LangGraph builder for multimodal RAG workflow
"""
import logging
from typing import Dict, Any, List, Optional
from langgraph.graph import StateGraph
from langgraph.constants import END
from langchain_core.messages import HumanMessage, AIMessage

from app.graph.state import GraphState
from app.graph.nodes.retrieval_node import RetrievalNode
from app.graph.nodes.generation_node import GenerationNode
# from app.graph.nodes.notification_node import NotificationNode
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
            "retrieval": RetrievalNode(),
            "reasoning": GenerationNode(),
            # "notification": NotificationNode(),
            "refusal": RefusalNode()
        }

    def build_graph(self):
        """Build the complete LangGraph workflow"""
        # Create graph with state
        self.graph = StateGraph(GraphState)

        # Sanity check for type checkers / runtime
        assert self.graph is not None, "StateGraph initialization failed"

        # Add nodes
        for node_name, node_instance in self.nodes.items():
            self.graph.add_node(node_name, node_instance.process)

        # Define edges
        self._define_edges()

        # Set entry point
        self.graph.set_entry_point("retrieval")

        # Compile graph
        compiled_graph = self.graph.compile()

        logger.info("LangGraph workflow built successfully")
        return compiled_graph

    def _define_edges(self):
        """Define the edges between nodes"""
        if self.graph is None:
            raise RuntimeError("Graph not initialized; call build_graph() first")
        # From retrieval node
        self.graph.add_conditional_edges(
            "retrieval",
            self._route_after_retrieval,
            {
                "reasoning": "reasoning",
                "refusal": "refusal"
            }
        )

        # From reasoning node
        self.graph.add_conditional_edges(
            "reasoning",
            self._route_after_reasoning,
            {
                # "notification": "notification",
                "refusal": "refusal",
                "end": END
            }
        )

        # From notification node (degraded)
        # self.graph.add_edge("notification", END)

        # From refusal node
        self.graph.add_edge("refusal", END)

    def _route_after_retrieval(self, state: GraphState) -> str:
        """Route decision after retrieval"""
        if getattr(state, 'should_refuse', False):
            return "refusal"
        else:
            return "reasoning"

    def _route_after_reasoning(self, state: GraphState) -> str:
        """Route decision after reasoning (notification degraded)"""
        # if getattr(state, 'needs_notification', False):
        #     return "notification"
        if getattr(state, 'should_refuse', False):
            return "refusal"
        else:
            return "end"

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
