"""
Ingestion Orchestrator - Connects ingestion to vector storage
"""
import logging
from pathlib import Path
from typing import List, Dict, Any
import uuid

from app.ingestion.ingestion_service import IngestionService
from app.storage.vector_store import VectorStore
from app.embeddings.manager import EmbeddingsManager
from app.config import settings

logger = logging.getLogger(__name__)


class IngestionOrchestrator:
    """Orchestrates end-to-end ingestion pipeline"""

    def __init__(self):
        self.ingestion_service = IngestionService()
        self.vector_store = VectorStore()
        self.embeddings_manager = EmbeddingsManager()
        logger.info("IngestionOrchestrator initialized")

    def ingest_and_store(self, file_path: Path, 
                        chunking_strategy: str = "character",
                        chunk_size: int = 235,
                        chunk_overlap: int = 30,
                        deduplicate: bool = True) -> Dict[str, Any]:
        """
        Complete ingestion pipeline: process file -> generate embeddings -> store
        
        Args:
            file_path: Path to file to ingest
            chunking_strategy: Chunking strategy
            chunk_size: Chunk size (default 235 for CLIP limit)
            chunk_overlap: Chunk overlap (default 30 chars)
            deduplicate: If True, delete existing chunks from this file before re-ingesting (default True)
            
        Returns:
            Ingestion result dictionary
        """
        try:
            logger.info(f"Starting ingestion pipeline for: {file_path}")
            
            # CRITICAL FIX: Delete old chunks from this file to prevent duplicates
            deleted_count = 0
            if deduplicate:
                file_path_str = str(file_path)
                logger.info(f"[DEDUP] Checking for existing chunks from: {file_path_str}")
                try:
                    deleted_count = self.vector_store.delete_by_source(file_path_str)
                    if deleted_count > 0:
                        logger.info(f"[DEDUP] Deleted {deleted_count} old chunks to prevent duplicates")
                except Exception as e:
                    logger.warning(f"Failed to delete old chunks (continuing anyway): {e}")

            # Step 1: Process file
            processing_result = self.ingestion_service.process_file(
                file_path,
                chunking_strategy=chunking_strategy,
                chunk_size=chunk_size,
                chunk_overlap=chunk_overlap
            )

            if processing_result.get('status') != 'success':
                return processing_result

            # Step 2: Prepare chunks for storage
            chunks = processing_result.get('chunks', [])
            
            if not chunks:
                logger.warning(f"No chunks generated for {file_path}")
                return {
                    **processing_result,
                    'vector_store_status': 'skipped',
                    'stored_chunks': 0
                }

            # Step 3: Add embeddings and prepare for vector store
            prepared_chunks = self._prepare_chunks_for_storage(
                chunks,
                file_path,
                processing_result
            )

            # Step 4: Store in vector database
            storage_result = self.vector_store.add_documents(prepared_chunks)

            logger.info(f"Ingestion complete: {storage_result.get('count', 0)} chunks stored")

            return {
                **processing_result,
                'vector_store_status': storage_result.get('status'),
                'stored_chunks': storage_result.get('count', 0),
                'collection': storage_result.get('collection'),
                'deleted_old_chunks': deleted_count  # Track deduplication
            }

        except Exception as e:
            logger.error(f"Ingestion pipeline failed for {file_path}: {e}")
            return {
                'file_path': str(file_path),
                'status': 'failed',
                'error': str(e)
            }

    def _prepare_chunks_for_storage(self, chunks: List[Dict], 
                                   file_path: Path,
                                   processing_result: Dict[str, Any]) -> List[Dict[str, Any]]:
        """Prepare chunks with embeddings for vector storage"""
        prepared = []

        for i, chunk in enumerate(chunks):
            # Generate unique ID if not present
            chunk_id = chunk.get('chunk_id') or f"{file_path.stem}_{i}_{uuid.uuid4().hex[:8]}"

            # Prepare chunk dictionary with complete metadata
            prepared_chunk = {
                'chunk_id': chunk_id,
                'content': chunk.get('content', chunk.get('text', '')),
                'source_file': str(file_path),
                'modality': chunk.get('modality', 'text'),
                'source_type': chunk.get('source_type', 'text'),
                'chunk_index': chunk.get('chunk_index', i),
                'total_chunks': chunk.get('total_chunks', len(chunks)),
                'prev_chunk_id': chunk.get('prev_chunk_id'),
                'next_chunk_id': chunk.get('next_chunk_id'),
                'metadata': {
                    'file_name': file_path.name,
                    'file_size': processing_result.get('file_size', 0),
                    'processor_type': processing_result.get('processor_type', 'unknown'),
                    'chunking_strategy': processing_result.get('chunking_strategy', 'unknown'),
                    **chunk.get('metadata', {})
                }
            }

            # Add embedding if not already present
            if 'embedding' in chunk:
                # Use pre-computed embedding (e.g., from audio/image processor)
                prepared_chunk['embedding'] = chunk['embedding']
            else:
                # Generate embedding for text content
                content = prepared_chunk['content']
                if content and content != '[IMAGE_VISUAL_EMBEDDING]':
                    # Verify content is within CLIP limit
                    if len(content) > 235:
                        logger.error(f"CRITICAL: Chunk {i} exceeds CLIP limit ({len(content)} chars) - this indicates chunking failure!")
                        # Skip this chunk to avoid data loss via truncation
                        continue
                    
                    try:
                        prepared_chunk['embedding'] = self.embeddings_manager.embed_text(content)
                    except Exception as e:
                        logger.error(f"Failed to embed chunk {i}: {e}")
                        continue
                else:
                    logger.warning(f"Skipping chunk {i}: no content or embedding")
                    continue

            prepared.append(prepared_chunk)

        return prepared

    def ingest_batch(self, file_paths: List[Path],
                    chunking_strategy: str = "character",
                    chunk_size: int = 235,
                    chunk_overlap: int = 30) -> List[Dict[str, Any]]:
        """Ingest multiple files"""
        results = []

        for file_path in file_paths:
            result = self.ingest_and_store(
                file_path,
                chunking_strategy,
                chunk_size,
                chunk_overlap
            )
            results.append(result)

        successful = sum(1 for r in results if r.get('status') == 'success')
        logger.info(f"Batch ingestion complete: {successful}/{len(results)} files successful")

        return results
