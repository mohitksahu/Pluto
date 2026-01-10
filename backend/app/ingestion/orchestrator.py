import os
from pathlib import Path
from app.ingestion.validators import file_validator
from app.ingestion.processors.image_processor import ImageProcessor
from app.ingestion.processors.audio_processor import AudioProcessor
from app.ingestion.processors.pdf_processor import PDFProcessor
from app.ingestion.chunking.text_chunker import micro_chunk_text
from app.storage.chromadb.collections import get_pluto_main_collection

def ingest_file(file_path: str):
	"""
	Orchestrates the ingestion pipeline: validate, process, chunk, embed, store.
	Args:
		file_path: Path to the file to ingest.
	Returns:
		List of inserted document IDs.
	"""
	file_path = Path(file_path)
	# 1. Validate
	if not file_validator.is_valid_file(file_path):
		raise ValueError(f"File {file_path} failed validation.")

	ext = file_path.suffix.lower()
	processor = None
	if ext in ImageProcessor().supported_extensions:
		processor = ImageProcessor()
		processed = processor.extract_text(file_path)
		# processed: list of dicts (visual/ocr)
		text_chunks = []
		for entry in processed:
			# For OCR entry, chunk the OCR text
			if entry['type'] == 'ocr':
				chunks = micro_chunk_text(entry['ocr_text'])
				for chunk in chunks:
					text_chunks.append({
						'embedding': entry['embedding'],
						'text': chunk['chunk'],
						'prev_chunk_id': chunk['prev_chunk_id'],
						'next_chunk_id': chunk['next_chunk_id'],
						'metadata': entry['metadata'],
						'file_path': entry['file_path'],
						'modality': 'image-ocr',
						'ocr_confidence': entry['ocr_confidence']
					})
			else:
				# Visual entry: no chunking, just store
				text_chunks.append({
					'embedding': entry['embedding'],
					'text': entry['ocr_text'],
					'prev_chunk_id': None,
					'next_chunk_id': None,
					'metadata': entry['metadata'],
					'file_path': entry['file_path'],
					'modality': 'image-visual',
					'ocr_confidence': entry['ocr_confidence']
				})
	elif ext in AudioProcessor().supported_extensions:
		processor = AudioProcessor()
		processed = processor.extract_text(file_path)
		# processed: list of dicts (segments)
		text_chunks = []
		for seg in processed:
			chunks = micro_chunk_text(seg['text'])
			for chunk in chunks:
				text_chunks.append({
					'embedding': seg['embedding'],
					'text': chunk['chunk'],
					'prev_chunk_id': chunk['prev_chunk_id'],
					'next_chunk_id': chunk['next_chunk_id'],
					'metadata': seg['metadata'],
					'file_path': seg['file_path'],
					'modality': 'audio',
					'start': seg['start'],
					'end': seg['end']
				})
	elif ext == '.pdf':
		processor = PDFProcessor()
		processed = processor.extract_text(file_path)
		# processed: list of dicts (pages)
		text_chunks = []
		for page in processed:
			chunks = micro_chunk_text(page['text'])
			for chunk in chunks:
				text_chunks.append({
					'embedding': None,  # Embedding to be filled after chunking
					'text': chunk['chunk'],
					'prev_chunk_id': chunk['prev_chunk_id'],
					'next_chunk_id': chunk['next_chunk_id'],
					'metadata': page['metadata'],
					'file_path': page['file_path'],
					'modality': 'pdf',
					'page_number': page['page_number']
				})
		# Embed each chunk
		from app.embeddings.models.multimodal_embedder import MultimodalEmbedder
		embedder = MultimodalEmbedder()
		for chunk in text_chunks:
			chunk['embedding'] = embedder.embed(chunk['text'])
	else:
		raise ValueError(f"Unsupported file extension: {ext}")

	# 5. Store in ChromaDB
	collection = get_pluto_main_collection()
	ids = []
	for i, chunk in enumerate(text_chunks):
		doc_id = f"{file_path.stem}_{i}"
		collection.add(
			embeddings=[chunk['embedding']],
			documents=[chunk['text']],
			metadatas=[{
				'file_path': chunk['file_path'],
				'modality': chunk['modality'],
				'metadata': chunk['metadata'],
				'prev_chunk_id': chunk['prev_chunk_id'],
				'next_chunk_id': chunk['next_chunk_id'],
				'ocr_confidence': chunk.get('ocr_confidence'),
				'start': chunk.get('start'),
				'end': chunk.get('end'),
				'page_number': chunk.get('page_number')
			}],
			ids=[doc_id]
		)
		ids.append(doc_id)
	return ids
