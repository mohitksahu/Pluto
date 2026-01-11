"""
Ingestion service for processing various document types
"""
import logging
from pathlib import Path
from typing import List, Dict, Any, Optional
from concurrent.futures import ThreadPoolExecutor, as_completed

from app.ingestion.processors.pdf_processor import PDFProcessor
from app.ingestion.processors.image_processor import ImageProcessor
from app.ingestion.processors.audio_processor import AudioProcessor
from app.ingestion.processors.text_processor import TextProcessor
from app.ingestion.chunking.text_chunker import micro_chunk_text
from app.config import settings

logger = logging.getLogger(__name__)



def get_chunker(chunking_strategy: str, chunk_size: int = 1000, overlap: int = 200):
    """Return a chunker function based on strategy. Only 'character' is supported for now."""
    from app.ingestion.chunking.text_chunker import micro_chunk_text
    class CharacterChunker:
        def chunk_text(self, text, metadata=None):
            raw_chunks = micro_chunk_text(text, chunk_size=chunk_size, chunk_overlap=overlap)
            # Add metadata to each chunk
            for chunk in raw_chunks:
                if metadata:
                    chunk.update(metadata)
                # Ensure required fields are present
                chunk.setdefault('content', chunk.get('chunk', ''))
                chunk.setdefault('modality', metadata.get('modality', 'text') if metadata else 'text')
            return raw_chunks
    if chunking_strategy == "character":
        return CharacterChunker()
    else:
        raise NotImplementedError(f"Chunking strategy '{chunking_strategy}' not implemented.")

class IngestionService:

    def __init__(self):
        self.processors = {
            'pdf': PDFProcessor(),
            'image': ImageProcessor(),
            'audio': AudioProcessor(),
            'text': TextProcessor()
        }

    def get_processor(self, file_path: Path):
        """Get the appropriate processor for a file"""
        for processor in self.processors.values():
            if processor.can_process(file_path):
                return processor
        return None

    def process_file(self, file_path: Path, chunking_strategy: str = "character",
                    chunk_size: int = 1000, chunk_overlap: int = 200) -> Dict[str, Any]:
        """
        Process a single file and return chunks

        Args:
            file_path: Path to the file to process
            chunking_strategy: Strategy for chunking ("character", "sentence", "page")
            chunk_size: Size of each chunk
            chunk_overlap: Overlap between chunks

        Returns:
            Dictionary containing processing results and chunks
        """
        try:
            logger.info(f"Processing file: {file_path}")

            # Get appropriate processor
            processor = self.get_processor(file_path)
            if not processor:
                raise ValueError(f"No processor available for file type: {file_path.suffix}")


            # Extract content
            extraction_result = processor.extract_text(file_path)

            # Handle different extraction result formats
            if isinstance(extraction_result, list) and extraction_result:
                # Check if this is a PDF, Audio, or Image (list of entries)
                first_item = extraction_result[0]
                if 'page_number' in first_item:
                    # PDF: aggregate all page text
                    content = '\n\n'.join(page.get('text', '') for page in extraction_result if page.get('text', '').strip())
                    modality = 'text'
                    metadata = first_item.get('metadata', {})
                    source_type = 'pdf'
                    total_chars = len(content)
                elif 'start' in first_item and 'end' in first_item:
                    # Audio: aggregate all transcription segments
                    content = ' '.join(segment.get('text', '') for segment in extraction_result if segment.get('text', '').strip())
                    modality = 'audio'
                    metadata = first_item.get('metadata', {})
                    source_type = 'audio'
                    total_chars = len(content)
                elif 'type' in first_item and first_item['type'] in ['visual', 'ocr']:
                    # Image: create chunks directly from processor results (already have embeddings)
                    # This handles both visual-only and visual+OCR images
                    chunks = []
                    for idx, entry in enumerate(extraction_result):
                        entry_type = entry.get('type', 'visual')
                        ocr_text = entry.get('ocr_text', '')
                        
                        # Create chunk with pre-computed embedding
                        chunk = {
                            'content': ocr_text if entry_type == 'ocr' and ocr_text else '[IMAGE_VISUAL_EMBEDDING]',
                            'embedding': entry.get('embedding'),
                            'modality': 'image',
                            'source_type': 'image',
                            'chunk_index': idx,
                            'total_chars': len(ocr_text) if ocr_text else 0,
                            'metadata': {
                                'source_file': str(file_path),
                                'extraction_type': entry_type,
                                'ocr_confidence': entry.get('ocr_confidence', 0),
                                **entry.get('metadata', {})
                            }
                        }
                        chunks.append(chunk)
                    
                    # Return early for images with direct chunks
                    result = {
                        'file_path': str(file_path),
                        'file_name': file_path.name,
                        'file_size': file_path.stat().st_size,
                        'processor_type': type(processor).__name__,
                        'extraction_result': extraction_result,
                        'chunks': chunks,
                        'total_chunks': len(chunks),
                        'chunking_strategy': 'direct',  # Images use direct embedding
                        'chunk_size': 0,
                        'chunk_overlap': 0,
                        'total_chars': sum(chunk.get('total_chars', 0) for chunk in chunks),
                        'status': 'success'
                    }
                    logger.info(f"Successfully processed {file_path.name}: {len(chunks)} image chunks created")
                    return result
                else:
                    # Other image formats (fallback to OCR text extraction)
                    main_result = extraction_result[0]
                    content = main_result.get('ocr_text', '') or main_result.get('content', '')
                    modality = main_result.get('type', 'image')
                    metadata = main_result.get('metadata', {})
                    source_type = main_result.get('source_type', 'image')
                    total_chars = len(content)
            else:
                # Single result (text files, etc.)
                main_result = extraction_result
                content = extraction_result.get('content', '')
                modality = extraction_result.get('modality', 'text')
                metadata = extraction_result.get('metadata', {})
                source_type = extraction_result.get('source_type', 'unknown')
                total_chars = extraction_result.get('total_chars', 0)

            # Get chunker
            chunker = get_chunker(chunking_strategy, chunk_size=chunk_size, overlap=chunk_overlap)

            # Create chunks
            chunks = chunker.chunk_text(
                content,
                metadata={
                    'source_file': str(file_path),
                    'modality': modality,
                    'source_type': source_type,
                    'extraction_metadata': metadata,
                    'total_chars': total_chars
                }
            )

            result = {
                'file_path': str(file_path),
                'file_name': file_path.name,
                'file_size': file_path.stat().st_size,
                'processor_type': type(processor).__name__,
                'extraction_result': extraction_result,
                'chunks': [self._chunk_to_dict(chunk) for chunk in chunks],
                'total_chunks': len(chunks),
                'chunking_strategy': chunking_strategy,
                'chunk_size': chunk_size,
                'chunk_overlap': chunk_overlap,
                'total_chars': total_chars,
                'status': 'success'
            }

            logger.info(f"Successfully processed {file_path.name}: {len(chunks)} chunks created")
            return result

        except Exception as e:
            logger.error(f"Failed to process file {file_path}: {e}")
            return {
                'file_path': str(file_path),
                'file_name': file_path.name,
                'error': str(e),
                'status': 'failed'
            }

    def process_batch(self, file_paths: List[Path], chunking_strategy: str = "character",
                     chunk_size: int = 1000, chunk_overlap: int = 200,
                     max_workers: int = 4) -> List[Dict[str, Any]]:
        """
        Process multiple files in parallel

        Args:
            file_paths: List of file paths to process
            chunking_strategy: Strategy for chunking
            chunk_size: Size of each chunk
            chunk_overlap: Overlap between chunks
            max_workers: Maximum number of parallel workers

        Returns:
            List of processing results
        """
        logger.info(f"Processing batch of {len(file_paths)} files")

        results = []

        # Process files in parallel
        with ThreadPoolExecutor(max_workers=max_workers) as executor:
            # Submit all tasks
            future_to_path = {
                executor.submit(self.process_file, file_path, chunking_strategy,
                              chunk_size, chunk_overlap): file_path
                for file_path in file_paths
            }

            # Collect results as they complete
            for future in as_completed(future_to_path):
                file_path = future_to_path[future]
                try:
                    result = future.result()
                    results.append(result)
                except Exception as e:
                    logger.error(f"Batch processing failed for {file_path}: {e}")
                    results.append({
                        'file_path': str(file_path),
                        'file_name': file_path.name,
                        'error': str(e),
                        'status': 'failed'
                    })

        # Sort results by original order
        results.sort(key=lambda x: file_paths.index(Path(x['file_path'])))

        successful = sum(1 for r in results if r.get('status') == 'success')
        logger.info(f"Batch processing completed: {successful}/{len(results)} files successful")

        return results

    def get_file_summary(self, file_path: Path) -> Dict[str, Any]:
        """
        Get summary information about a file without full processing

        Args:
            file_path: Path to the file

        Returns:
            Summary dictionary
        """
        try:
            processor = self.get_processor(file_path)
            if processor:
                return processor.get_summary(file_path)
            else:
                return {
                    'file_name': file_path.name,
                    'file_size': file_path.stat().st_size,
                    'can_process': False,
                    'error': 'Unsupported file type'
                }
        except Exception as e:
            logger.error(f"Failed to get summary for {file_path}: {e}")
            return {
                'file_name': file_path.name,
                'file_size': file_path.stat().st_size,
                'can_process': False,
                'error': str(e)
            }

    def validate_files(self, file_paths: List[Path]) -> Dict[str, Any]:
        """
        Validate a list of files for processing

        Args:
            file_paths: List of file paths to validate

        Returns:
            Validation results
        """
        valid_files = []
        invalid_files = []

        for file_path in file_paths:
            if file_path.exists():
                processor = self.get_processor(file_path)
                if processor:
                    valid_files.append(str(file_path))
                else:
                    invalid_files.append({
                        'file_path': str(file_path),
                        'error': 'Unsupported file type'
                    })
            else:
                invalid_files.append({
                    'file_path': str(file_path),
                    'error': 'File does not exist'
                })

        return {
            'valid_files': valid_files,
            'invalid_files': invalid_files,
            'total_valid': len(valid_files),
            'total_invalid': len(invalid_files)
        }

    def _chunk_to_dict(self, chunk: dict) -> Dict[str, Any]:
        """Convert chunk object to dictionary (for compatibility)"""
        return dict(chunk) if isinstance(chunk, dict) else {}