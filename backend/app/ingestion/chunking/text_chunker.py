# Micro-Chunking Shield using RecursiveCharacterTextSplitter
from typing import List, Dict
import uuid
from langchain.text_splitter import RecursiveCharacterTextSplitter

def micro_chunk_text(text: str, chunk_size: int = 235, chunk_overlap: int = 30) -> List[Dict]:
	"""
	Splits text into micro-chunks of specified size to fit CLIP's 77-token limit.
	Includes prev/next IDs for context stitching.
	"""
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
