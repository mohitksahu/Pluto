"""
Prompt Builder for evidence-grounded generation
"""
import logging
from typing import List, Dict, Any, Optional

logger = logging.getLogger(__name__)


def build_multimodal_prompt(retrieved_documents: List[Dict[str, Any]], 
                            query: Optional[str] = None) -> str:
    """
    Build a prompt for evidence-grounded generation
    
    Args:
        retrieved_documents: List of retrieved document dictionaries
        query: Optional query to include
        
    Returns:
        Formatted prompt string
    """
    if not retrieved_documents:
        return "No evidence available."

    # Build context from retrieved documents
    context_parts = []
    
    for i, doc in enumerate(retrieved_documents[:10], 1):  # Limit to top 10
        content = doc.get('content', doc.get('text', ''))
        metadata = doc.get('metadata', {})
        modality = metadata.get('modality', 'unknown')
        source = metadata.get('source_file', 'unknown')
        
        # Format each piece of evidence
        context_parts.append(
            f"[Evidence {i}] (Source: {source}, Type: {modality})\n{content}\n"
        )

    context = "\n".join(context_parts)

    # Build the full prompt
    if query:
        prompt = f"""You are a precise AI assistant that answers questions based strictly on provided evidence. You must:
1. Only use information from the evidence below
2. Cite sources using [Evidence N] format
3. If evidence is insufficient, explicitly state what information is missing
4. Distinguish facts from inferences
5. If evidence conflicts, present multiple viewpoints

Evidence:
{context}

Question: {query}

Answer (cite sources):"""
    else:
        prompt = f"""Based on the following evidence, provide a comprehensive summary. Cite sources using [Evidence N] format.

Evidence:
{context}

Summary:"""

    return prompt


def build_evaluation_prompt(query: str, evidence: List[str]) -> str:
    """
    Build a prompt for evidence evaluation
    
    Args:
        query: User query
        evidence: List of evidence strings
        
    Returns:
        Evaluation prompt
    """
    evidence_text = "\n\n".join([f"Evidence {i+1}: {e}" for i, e in enumerate(evidence)])

    prompt = f"""Evaluate whether the provided evidence is sufficient to answer this question:

Question: {query}

{evidence_text}

Evaluation:
1. Sufficiency: (Sufficient/Partial/Insufficient)
2. Confidence Level: (High/Medium/Low)
3. Missing Information: (if any)
4. Recommendation: (Answer/Request More Info/Refuse)

Provide your evaluation:"""

    return prompt


def build_conflict_detection_prompt(evidence_pieces: List[str]) -> str:
    """
    Build a prompt for detecting conflicts in evidence
    
    Args:
        evidence_pieces: List of evidence strings
        
    Returns:
        Conflict detection prompt
    """
    evidence_text = "\n\n".join([f"Statement {i+1}: {e}" for i, e in enumerate(evidence_pieces)])

    prompt = f"""Analyze these statements for contradictions or conflicts:

{evidence_text}

Analysis:
1. Are there any contradictions? (Yes/No)
2. If yes, describe the conflicts:
3. Which statements are most reliable?

Provide your analysis:"""

    return prompt
