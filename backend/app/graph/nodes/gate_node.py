"""
Compatibility Gate Node - Topic and Concept Matching
Binary text-based check before retrieval to prevent semantic overlap hallucinations
"""
import logging
from app.graph.state import GraphState
from app.storage.chromadb.client import ChromaDBClient
from app.utils.topic_utils import topics_match, concepts_match

logger = logging.getLogger(__name__)


class CompatibilityGateNode:
    """
    Binary gate that checks if query topics/concepts exist in knowledge base.
    Prevents retrieval when query is clearly out of scope.
    """
    
    def __init__(self):
        self.chroma_client = ChromaDBClient()
    
    async def run(self, state: GraphState) -> GraphState:
        """
        Check if query is compatible with knowledge base.
        
        Logic:
        1. If query topic matches any document topic → ALLOW
        2. If ANY query concept matches knowledge concepts → ALLOW
        3. Otherwise → REFUSE
        """
        query_topic = state.get('query_topic', 'Unknown')
        query_concepts = state.get('query_concepts', [])
        
        logger.info(f"[GATE] Checking compatibility for topic='{query_topic}', concepts={query_concepts}")
        
        # Fetch knowledge catalog
        catalog = self.chroma_client.get_knowledge_catalog()
        state['knowledge_base_summary'] = catalog
        
        document_topics = catalog.get('topics', [])
        document_concepts = catalog.get('concepts', [])
        
        logger.info(f"[GATE] Knowledge base: {len(document_topics)} topics, {len(document_concepts)} concepts")
        
        # Empty knowledge base → allow (will fail later at retrieval with proper message)
        if not document_topics and not document_concepts:
            logger.warning("[GATE] Empty knowledge base - allowing query")
            state['is_allowed'] = True
            return state
        
        # Rule 1: Topic match
        if topics_match(query_topic, document_topics):
            logger.info(f"[GATE] CHECK Topic match: '{query_topic}' matches KB topics")
            state['is_allowed'] = True
            return state
        
        # Rule 2: Concept match
        if concepts_match(query_concepts, document_concepts):
            logger.info(f"[GATE] CHECK Concept match: {query_concepts} overlaps with KB concepts")
            state['is_allowed'] = True
            return state
        
        # No match → refuse
        logger.warning(f"[GATE] FAIL No match: Query incompatible with knowledge base")
        state['is_allowed'] = False
        state['is_out_of_scope'] = True
        
        return state


# Singleton instance
compatibility_gate = CompatibilityGateNode()
