# Micro-Chunking Shield using RecursiveCharacterTextSplitter
from typing import List, Dict
import uuid
from langchain.text_splitter import RecursiveCharacterTextSplitter

def micro_chunk_text(text: str, chunk_size: int = 235, chunk_overlap: int = 30) -> List[Dict]:
	"""
	Splits text into micro-chunks of specified size to fit CLIP's 77-token (235-char) limit.
	Includes prev/next IDs for context stitching.

	Usage in Hybrid Pipeline:
	1. First, use semantic_chunk_text from semantic_chunker.py to split text by topic/meaning.
	2. Then, for each semantic chunk, use micro_chunk_text to enforce the strict size limit for CLIP.
	This ensures both semantic coherence and technical safety for embedding.
	
	Args:
		text: Input text to chunk
		chunk_size: Maximum characters per chunk (default 235 for CLIP's 77-token limit)
		chunk_overlap: Overlap between chunks for context preservation
		
	Returns:
		List of chunk dictionaries with content, IDs, and linking metadata
	"""
	# Enforce CLIP's limit strictly
	if chunk_size > 235:
		import logging
		logging.warning(f"chunk_size {chunk_size} exceeds CLIP limit, capping at 235")
		chunk_size = 235
	
	splitter = RecursiveCharacterTextSplitter(
		chunk_size=chunk_size,
		chunk_overlap=chunk_overlap,
		length_function=len,
		separators=["\n\n", "\n", ". ", " ", ""]
	)
	raw_chunks = splitter.split_text(text)
	processed_chunks = []
	chunk_ids = [str(uuid.uuid4()) for _ in range(len(raw_chunks))]
	for i, chunk_content in enumerate(raw_chunks):
		processed_chunks.append({
			"id": chunk_ids[i],
			"chunk": chunk_content,
			"prev_chunk_id": chunk_ids[i-1] if i > 0 else None,
			"next_chunk_id": chunk_ids[i+1] if i < len(chunk_ids) - 1 else None
		})
	return processed_chunks
