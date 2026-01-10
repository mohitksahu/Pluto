"""
Text chunking utilities for document processing
"""
import logging
from typing import List, Dict, Any, Optional
from dataclasses import dataclass

logger = logging.getLogger(__name__)


@dataclass
class Chunk:
    """Represents a text chunk with metadata"""
    content: str
    chunk_id: str
    source_file: str
    modality: str
    source_type: str
    start_pos: int = 0
    end_pos: int = 0
    metadata: Optional[Dict[str, Any]] = None


class TextChunker:
    """Base class for text chunking strategies"""

    def __init__(self, chunk_size: int = 1000, overlap: int = 200):
        self.chunk_size = chunk_size
        self.overlap = overlap

    def chunk_text(self, text: str, metadata: Optional[Dict[str, Any]] = None) -> List[Chunk]:
        """
        Chunk text into smaller pieces

        Args:
            text: Text to chunk
            metadata: Optional metadata to include

        Returns:
            List of Chunk objects
        """
        raise NotImplementedError


class CharacterChunker(TextChunker):
    """Chunk text based on character count"""

    def chunk_text(self, text: str, metadata: Optional[Dict[str, Any]] = None) -> List[Chunk]:
        chunks = []
        start = 0
        chunk_id = 0

        while start < len(text):
            end = start + self.chunk_size

            # If we're not at the end, try to find a good break point
            if end < len(text):
                # Look for sentence endings within the last 100 characters
                search_end = min(end + 100, len(text))
                search_start = max(end - 100, start)

                best_break = end
                for i in range(search_start, search_end):
                    if text[i] in '.!?\n':
                        best_break = i + 1
                        break

                end = best_break

            chunk_content = text[start:end].strip()
            if chunk_content:
                chunk = Chunk(
                    content=chunk_content,
                    chunk_id=f"chunk_{chunk_id}",
                    source_file=metadata.get('source_file', '') if metadata else '',
                    modality=metadata.get('modality', 'text') if metadata else 'text',
                    source_type=metadata.get('source_type', 'text') if metadata else 'text',
                    start_pos=start,
                    end_pos=end,
                    metadata=metadata
                )
                chunks.append(chunk)
                chunk_id += 1

            # Move start position with overlap
            start = end - self.overlap

        return chunks


class SentenceChunker(TextChunker):
    """Chunk text based on sentences"""

    def chunk_text(self, text: str, metadata: Optional[Dict[str, Any]] = None) -> List[Chunk]:
        import re

        # Split text into sentences
        sentence_pattern = r'(?<=[.!?])\s+'
        sentences = re.split(sentence_pattern, text)

        chunks = []
        current_chunk = ""
        chunk_id = 0
        start_pos = 0

        for sentence in sentences:
            if not sentence.strip():
                continue

            # Check if adding this sentence would exceed chunk size
            if len(current_chunk + sentence) > self.chunk_size and current_chunk:
                # Create chunk
                chunk = Chunk(
                    content=current_chunk.strip(),
                    chunk_id=f"chunk_{chunk_id}",
                    source_file=metadata.get('source_file', '') if metadata else '',
                    modality=metadata.get('modality', 'text') if metadata else 'text',
                    source_type=metadata.get('source_type', 'text') if metadata else 'text',
                    start_pos=start_pos,
                    end_pos=start_pos + len(current_chunk),
                    metadata=metadata
                )
                chunks.append(chunk)
                chunk_id += 1

                # Start new chunk with overlap
                overlap_text = self._get_overlap_text(current_chunk)
                current_chunk = overlap_text + sentence
                start_pos += len(current_chunk) - len(overlap_text)
            else:
                current_chunk += sentence

        # Add final chunk
        if current_chunk.strip():
            chunk = Chunk(
                content=current_chunk.strip(),
                chunk_id=f"chunk_{chunk_id}",
                source_file=metadata.get('source_file', '') if metadata else '',
                modality=metadata.get('modality', 'text') if metadata else 'text',
                source_type=metadata.get('source_type', 'text') if metadata else 'text',
                start_pos=start_pos,
                end_pos=start_pos + len(current_chunk),
                metadata=metadata
            )
            chunks.append(chunk)

        return chunks

    def _get_overlap_text(self, text: str) -> str:
        """Get overlap text from the end of current chunk"""
        overlap_size = min(self.overlap, len(text))
        return text[-overlap_size:]


class PageChunker(TextChunker):
    """Chunk text based on pages (for PDF documents)"""

    def chunk_text(self, text: str, metadata: Optional[Dict[str, Any]] = None) -> List[Chunk]:
        # For page-based chunking, assume text is already page-separated
        pages = text.split('\n\n')  # Assuming pages are separated by double newlines

        chunks = []
        chunk_id = 0
        start_pos = 0

        for page_content in pages:
            if not page_content.strip():
                continue

            chunk = Chunk(
                content=page_content.strip(),
                chunk_id=f"chunk_{chunk_id}",
                source_file=metadata.get('source_file', '') if metadata else '',
                modality=metadata.get('modality', 'text') if metadata else 'text',
                source_type=metadata.get('source_type', 'pdf') if metadata else 'pdf',
                start_pos=start_pos,
                end_pos=start_pos + len(page_content),
                metadata=metadata
            )
            chunks.append(chunk)
            chunk_id += 1
            start_pos += len(page_content) + 2  # +2 for the separator

        return chunks


def get_chunker(chunking_strategy: str = "character", **kwargs) -> TextChunker:
    """
    Factory function to get appropriate chunker

    Args:
        chunking_strategy: Type of chunking ("character", "sentence", "page")
        **kwargs: Additional arguments for chunker

    Returns:
        TextChunker instance
    """
    chunkers = {
        "character": CharacterChunker,
        "sentence": SentenceChunker,
        "page": PageChunker
    }

    chunker_class = chunkers.get(chunking_strategy.lower())
    if not chunker_class:
        logger.warning(f"Unknown chunking strategy: {chunking_strategy}, using character chunker")
        chunker_class = CharacterChunker

    return chunker_class(**kwargs)