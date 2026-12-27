"""
Ingestion Orchestrator - Routes files to appropriate processors and stores embeddings
"""
from pathlib import Path
from typing import Any, Dict, Optional

from pydantic import BaseModel, Field

from app.services.clip_features import image_feature
from app.services.model_manager import Priority
from app.services.ollama_models import embed, generate
from app.core.logging_config import get_safe_logger


class DocumentInfo(BaseModel):
    topic: str = Field(min_length=1)
    concepts: list[str]


logger = get_safe_logger(__name__)


class IngestionOrchestrator:
    """
    Orchestrates the document ingestion pipeline:
    1. Routes files to appropriate processor
    2. Generates EmbeddingGemma 2 embeddings for all content
    3. Stores in Qdrant vector database with metadata
    """
    
    _instance = None
    _initialized = False
    
    def __new__(cls):
        if cls._instance is None:
            cls._instance = super(IngestionOrchestrator, cls).__new__(cls)
        return cls._instance
    
    def __init__(self):
        if IngestionOrchestrator._initialized:
            return
        
        self._vector_store = None
        self._processors = None
        
        IngestionOrchestrator._initialized = True
        logger.info("[OK] IngestionOrchestrator initialized")
    
    @property
    def vector_store(self):
        if self._vector_store is None:
            from app.storage.vector_store import VectorStore
            self._vector_store = VectorStore()
        return self._vector_store
    
    @property
    def processors(self):
        if self._processors is None:
            from app.ingestion.processors import (
                TextProcessor, ImageProcessor, AudioProcessor, PDFProcessor
            )
            self._processors = {
                'text': TextProcessor(),
                'image': ImageProcessor(),
                'audio': AudioProcessor(),
                'pdf': PDFProcessor(),  # Dedicated PDF processor
            }
        return self._processors
    
    def ingest_and_store(
        self,
        file_path: str,
        session_id: str,
        metadata: Optional[Dict[str, Any]] = None,
        **kwargs
    ) -> Dict[str, Any]:
        """
        Main ingestion pipeline:
        1. Determine file type and get processor
        2. Process file into chunks
        3. Generate EmbeddingGemma 2 embeddings
        4. Store in Qdrant with metadata
        """
        file_path = Path(file_path)
        metadata = metadata or {}
        
        logger.info(f"[START] Processing: {file_path.name}")
        
        try:
            # Get appropriate processor
            processor = self._get_processor(file_path)
            processor_name = processor.__class__.__name__
            
            logger.info(f"[ANALYZE] Using {processor_name} for {file_path.suffix}")
            
            # Process file into chunks
            chunks = processor.process(str(file_path), metadata)
            
            if not chunks:
                logger.warning(f"[WARN] No content extracted from {file_path.name}")
                return {
                    "status": "warning",
                    "message": "No content extracted",
                    "chunks": 0,
                    "indexed": 0
                }
            
            logger.info(f"[OK] Extracted {len(chunks)} chunks")
            
            # Run bulk embedding before the first topic call so a cold GPU is
            # usable without evicting an already resident Qwen.
            batch_vectors = [
                vector
                for i in range(0, len(chunks), 8)
                for vector in embed([c["content"] for c in chunks[i:i + 8]], bulk=len(chunks) >= 4)
            ]
            # Extract document knowledge (topic, concepts) using LLM
            document_topic, document_concepts = self._extract_document_knowledge(chunks)
            
            logger.info(f"[STATS] Document metadata:")
            logger.info(f"  [TAG] Topic: '{document_topic}'")
            if document_concepts:
                logger.info(f"  [KEY] Concepts: {document_concepts[:5]}...")
            
            # Prepare chunks with EmbeddingGemma 2 embeddings
            prepared = self._prepare_chunks_with_embeddings(
                chunks=chunks,
                batch_vectors=batch_vectors,
                session_id=session_id,
                document_topic=document_topic,
                document_concepts=document_concepts,
                source_file=str(file_path),
                metadata=metadata
            )
            
            # Log summary by modality
            modality_counts = {}
            for c in prepared:
                mod = c.get('payload', {}).get('modality', 'unknown')
                modality_counts[mod] = modality_counts.get(mod, 0) + 1
            
            logger.info(f"[PKG] Prepared {len(prepared)} chunks:")
            for mod, count in modality_counts.items():
                logger.info(f"  [{mod.upper()}]: {count}")
            
            # Store in Qdrant vector database
            result = self.vector_store.add_documents(prepared)
            
            if result.get('status') == 'success':
                logger.info(f"[OK] Indexed {result.get('indexed', 0)} documents")
                return {
                    "status": "success",
                    "message": f"Ingested {file_path.name}",
                    "chunks": len(prepared),
                    "indexed": result.get('indexed', 0),
                    "topic": document_topic,
                    "concepts": document_concepts,
                    "modalities": modality_counts
                }
            else:
                raise Exception(result.get('message', 'Storage error'))
                
        except Exception as e:
            logger.error(f"[FAIL] Ingestion failed for {file_path.name}: {e}")
            raise
    
    def _get_processor(self, file_path: Path):
        """Get appropriate processor for file type"""
        suffix = file_path.suffix.lower()
        
        # PDF gets dedicated processor (extracts both text AND images)
        if suffix == '.pdf':
            return self.processors['pdf']
        
        # Extension mapping for other file types
        extension_map = {
            # Text files
            '.txt': 'text',
            '.md': 'text',
            '.html': 'text',
            '.htm': 'text',
            '.json': 'text',
            '.xml': 'text',
            '.csv': 'text',
            # Image files
            '.jpg': 'image',
            '.jpeg': 'image',
            '.png': 'image',
            '.gif': 'image',
            '.bmp': 'image',
            '.webp': 'image',
            '.tiff': 'image',
            '.tif': 'image',
            # Audio files
            '.mp3': 'audio',
            '.wav': 'audio',
            '.m4a': 'audio',
            '.ogg': 'audio',
            '.flac': 'audio',
            '.aac': 'audio',
            '.wma': 'audio',
        }
        
        processor_type = extension_map.get(suffix, 'text')
        return self.processors[processor_type]
    
    def _extract_document_knowledge(self, chunks):
        info = generate("Identify a short topic and key concepts directly supported by these excerpts.",
                        {"excerpts": [c["content"] for c in chunks[:8]]}, DocumentInfo, priority=Priority.BULK,
                        example={"topic": "Short topic", "concepts": ["term", "another term"]})
        return info.topic, info.concepts

    def _prepare_chunks_with_embeddings(self, chunks, batch_vectors, session_id, document_topic,
                                        document_concepts, source_file, metadata):
        source = metadata.get("original_filename") or Path(source_file).name
        user = metadata.get("user_id", "local")
        prepared = []
        image_vectors = {}
        audio_vector = None
        for index, (chunk, vector) in enumerate(zip(chunks, batch_vectors, strict=True)):
            modality = chunk["modality"]
            payload = {
                "user_id": user, "session": session_id, "session_id": session_id,
                "source": source, "source_file": source_file, "file_name": Path(source_file).name,
                "modality": modality, "topic": document_topic, "document_topic": document_topic,
                "document_concepts": document_concepts, "chunk": index, "chunk_index": index,
                "chunk_id": chunk["chunk_id"], "total_chunks": len(chunks),
                "content": chunk["content"], "source_type": chunk["source_type"],
                "page_number": chunk.get("page_number"), "image_path": chunk.get("image_path"),
                "duration": chunk.get("duration"),
            }
            point = {"id": chunk["chunk_id"], "payload": payload, "text_embedding": vector}
            if modality == "image":
                image = chunk["image_data"]
                if image not in image_vectors:
                    image_vectors[image] = (embed([image])[0], image_feature(image))
                point["image_embedding"], clip = image_vectors[image]
                if clip:
                    payload["clip_vit_b32"] = clip
            elif modality == "audio":
                if audio_vector is None and chunk.get("audio_data"):
                    audio_vector = embed([chunk["audio_data"]], media="audio")[0]
                point["audio_embedding"] = audio_vector or vector
            prepared.append(point)
        return prepared
