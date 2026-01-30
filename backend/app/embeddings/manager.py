"""
Embeddings Manager - Unified interface for multimodal embeddings with caching
"""
import logging
from typing import List, Union, Dict, Any
from pathlib import Path
from PIL import Image
import numpy as np
import hashlib
from functools import lru_cache

from app.embeddings.models.multimodal_embedder import MultimodalEmbedder
from app.config import settings

logger = logging.getLogger(__name__)


class EmbeddingsManager:
    """Centralized manager for generating embeddings across modalities"""

    def __init__(self):
        self.embedder = MultimodalEmbedder()
        self._text_cache = {}  # In-memory cache
        self._cache_max_size = 1000
        logger.info("EmbeddingsManager initialized with caching")

    def embed_text(self, text: str, use_cache: bool = True) -> List[float]:
        """Generate embedding for text with caching"""
        try:
            # Check cache first
            if use_cache:
                text_hash = hashlib.md5(text.encode()).hexdigest()
                if text_hash in self._text_cache:
                    logger.debug("Cache hit for text embedding")
                    return self._text_cache[text_hash]
            
            # Generate embedding
            embedding = self.embedder.embed(text)
            
            # Store in cache (FIFO eviction)
            if use_cache:
                if len(self._text_cache) >= self._cache_max_size:
                    first_key = next(iter(self._text_cache))
                    del self._text_cache[first_key]
                self._text_cache[text_hash] = embedding
            
            return embedding
        except Exception as e:
            logger.error(f"Failed to embed text: {e}")
            raise

    def embed_image(self, image: Union[str, Path, Image.Image]) -> List[float]:
        """
        Generate embedding for image
        
        Args:
            image: PIL Image, or path to image file
            
        Returns:
            List of floats representing the embedding
        """
        try:
            if isinstance(image, (str, Path)):
                image = Image.open(image)
            
            embedding = self.embedder.embed(image)
            return embedding
        except Exception as e:
            logger.error(f"Failed to embed image: {e}")
            raise

    def embed_batch_text(self, texts: List[str], batch_size: int = 32) -> List[List[float]]:
        """Generate embeddings with batching for better throughput"""
        embeddings = []
        
        for i in range(0, len(texts), batch_size):
            batch = texts[i:i + batch_size]
            logger.debug(f"Processing batch {i//batch_size + 1}")
            
            for text in batch:
                try:
                    embedding = self.embed_text(text, use_cache=True)
                    embeddings.append(embedding)
                except Exception as e:
                    logger.error(f"Failed to embed text: {e}")
                    embeddings.append([0.0] * 512)
        
        return embeddings

    def clear_cache(self):
        """Clear embedding cache"""
        self._text_cache.clear()
        logger.info("Embedding cache cleared")

    def embed_batch_images(self, images: List[Union[str, Path, Image.Image]]) -> List[List[float]]:
        """
        Generate embeddings for multiple images
        
        Args:
            images: List of PIL Images or paths
            
        Returns:
            List of embeddings
        """
        embeddings = []
        for image in images:
            try:
                embedding = self.embed_image(image)
                embeddings.append(embedding)
            except Exception as e:
                logger.error(f"Failed to embed image in batch: {e}")
                embeddings.append([0.0] * 512)
        
        return embeddings

    def embed_chunks(self, chunks: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
        """
        Add embeddings to text chunks
        
        Args:
            chunks: List of chunk dictionaries with 'content' field
            
        Returns:
            Chunks with added 'embedding' field
        """
        for chunk in chunks:
            try:
                content = chunk.get('content', chunk.get('text', ''))
                if content:
                    chunk['embedding'] = self.embed_text(content)
                else:
                    logger.warning(f"Empty content in chunk: {chunk.get('chunk_id', 'unknown')}")
                    chunk['embedding'] = [0.0] * 512
            except Exception as e:
                logger.error(f"Failed to embed chunk: {e}")
                chunk['embedding'] = [0.0] * 512
        
        return chunks

    def get_embedding_dimension(self) -> int:
        """Get the dimension of embeddings"""
        return 512  # CLIP embeddings are 512-dimensional
