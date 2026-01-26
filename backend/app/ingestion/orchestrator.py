"""
Ingestion Orchestrator - Connects ingestion to vector storage
"""
import logging
import re
from pathlib import Path
from typing import List, Dict, Any
import uuid

from app.ingestion.ingestion_service import IngestionService
from app.storage.vector_store import VectorStore
from app.embeddings.manager import EmbeddingsManager
from app.reasoning.llm.llama_reasoner import LlamaReasoner
from app.config import settings

logger = logging.getLogger(__name__)


class IngestionOrchestrator:
    """Orchestrates end-to-end ingestion pipeline"""

    def __init__(self):
        self.ingestion_service = IngestionService()
        self.vector_store = VectorStore()
        self.embeddings_manager = EmbeddingsManager()
        self.llama_reasoner = LlamaReasoner()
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

            # Step 3: Extract document topic and concepts using Llama
            document_topic, document_concepts = self._extract_document_knowledge(chunks, file_path)
            logger.info(f"[KNOWLEDGE EXTRACTION] Topic: '{document_topic}', Concepts: {document_concepts[:5]}...")
            
            # Step 4: Add embeddings and prepare for vector store with knowledge metadata
            prepared_chunks = self._prepare_chunks_for_storage(
                chunks,
                file_path,
                processing_result,
                document_topic,
                document_concepts
            )

            # Step 5: Store in vector database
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
                                   processing_result: Dict[str, Any],
                                   document_topic: str = 'Unknown',
                                   document_concepts: List[str] = None) -> List[Dict[str, Any]]:
        """Prepare chunks with embeddings for vector storage"""
        if document_concepts is None:
            document_concepts = []
        prepared = []

        for i, chunk in enumerate(chunks):
            # Generate unique ID if not present
            chunk_id = chunk.get('chunk_id') or str(uuid.uuid4())

            # Prepare chunk dictionary with complete metadata including document topic and concepts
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
                'document_topic': document_topic,
                'document_concepts': document_concepts,  # Store as list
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

    def _extract_document_knowledge(self, chunks: List[Dict], file_path: Path) -> tuple:
        """
        Extract both topic and key concepts from document using Llama.
        
        Args:
            chunks: List of document chunks
            file_path: Path to the source file
            
        Returns:
            Tuple of (document_topic, document_concepts)
        """
        from app.utils.topic_utils import clean_llm_topic_response
        
        try:
            # Combine first 3 chunks for knowledge extraction
            sample_text = " ".join([
                c.get('content', c.get('text', ''))
                for c in chunks[:3]
            ])[:1500]  # Limit to 1500 chars
            
            if not sample_text.strip():
                logger.warning(f"No text content for knowledge extraction from {file_path.name}")
                return self._fallback_topic_from_filename(file_path), []
            
            # Extract both topic and concepts with STRICT formatting
            knowledge_prompt = f"""Analyze this document and extract:
1. Main Topic (2-3 words maximum)
2. Key Concepts (10-15 specific technical nouns ONLY - no verbs, adjectives, or common words)

RULES FOR CONCEPTS:
- Extract ONLY important technical nouns (e.g., "photosynthesis", "mitochondria", "neural network")
- NO common words like "both", "inside", "outside", "process", "system"
- NO verbs or adjectives
- Focus on domain-specific terminology

Format:
Topic: [topic name]
Concepts: [concept1, concept2, concept3, ...]

Examples:
Document about plants: Topic: Plant Biology | Concepts: photosynthesis, chlorophyll, carbon dioxide, sunlight, glucose, oxygen, chloroplasts, stomata, mesophyll
Document about AI: Topic: Artificial Intelligence | Concepts: neural networks, machine learning, algorithms, training data, models, inference, backpropagation, gradient descent

Document excerpt:
{sample_text}

Output:"""
            
            knowledge_response = self.llama_reasoner.generate(
                prompt=knowledge_prompt,
                max_tokens=80,
                temperature=0.0,
                stop_sequences=["\n\n", "Document:", "Example"]
            )
            
            # Parse response
            document_topic = "Unknown"
            document_concepts = []
            
            lines = knowledge_response.strip().split('|')
            for line in lines:
                line = line.strip()
                if line.lower().startswith('topic:'):
                    raw_topic = line.replace('Topic:', '').replace('topic:', '').strip()
                    document_topic = clean_llm_topic_response(raw_topic)
                    logger.debug(f"[TOPIC EXTRACTION] Raw: '{raw_topic}' -> Cleaned: '{document_topic}'")
                elif line.lower().startswith('concepts:'):
                    concepts_str = line.replace('Concepts:', '').replace('concepts:', '').strip()
                    document_concepts = [c.strip().lower() for c in concepts_str.split(',') if c.strip()]
            
            # Validate and apply fallbacks
            if not document_topic or len(document_topic) < 3:
                logger.warning(f"Topic extraction failed, using filename fallback")
                document_topic = self._fallback_topic_from_filename(file_path)
            
            if not document_concepts:
                logger.warning(f"Concept extraction failed, extracting from text")
                from app.utils.topic_utils import extract_concepts_from_text
                document_concepts = extract_concepts_from_text(sample_text, max_concepts=15)
            
            # Limit concepts to reasonable number
            document_concepts = document_concepts[:20]
            
            logger.info(f"[KNOWLEDGE] Extracted from {file_path.name}: topic='{document_topic}', {len(document_concepts)} concepts")
            return document_topic, document_concepts
            
        except Exception as e:
            logger.error(f"Knowledge extraction failed for {file_path.name}: {e}")
            return self._fallback_topic_from_filename(file_path), []
    
    def _fallback_topic_from_filename(self, file_path: Path) -> str:
        """Extract topic from filename as last resort"""
        # Remove extension and clean filename
        name = file_path.stem
        # Remove common separators and numbers
        name = re.sub(r'[_\-\d]+', ' ', name)
        # Take first 1-3 words
        words = name.split()[:3]
        topic = ' '.join(words).title()
        logger.info(f"[FALLBACK] Using filename-based topic: '{topic}'")
        return topic if topic else "General"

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
