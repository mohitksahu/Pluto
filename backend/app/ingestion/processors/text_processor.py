"""
Text Processor - Handles plain text files (.txt, .md, .html, etc.)
NOTE: PDFs are handled by PDFProcessor, not this processor
"""
import re
from pathlib import Path
from typing import Dict, Any, List, Optional
from .chunks import chunks as make_chunks

from app.core.logging_config import get_safe_logger
from app.ingestion.processors.base_processor import BaseProcessor
from app.config import settings

logger = get_safe_logger(__name__)


class TextProcessor(BaseProcessor):
    """Process plain text files"""
    
    def __init__(self):
        super().__init__()
        # NOTE: .pdf is NOT included - PDFProcessor handles PDFs
        self.supported_extensions = ['.txt', '.md', '.html', '.json', '.csv', '.xml']
        self.chunk_size = 512
        self.chunk_overlap = 50
    
    def process(
        self,
        file_path: str,
        metadata: Optional[Dict[str, Any]] = None
    ) -> List[Dict[str, Any]]:
        """Process text file and return chunks"""
        file_path = Path(file_path)
        metadata = metadata or {}
        
        logger.info(f"Processing document_id={file_path.stem}")
        
        try:
            # Read text content
            text = self._read_text_file(file_path)
            
            if not text.strip():
                logger.warning(f"No text content extracted from {file_path.name}")
                return []
            
            # Clean text
            text = self._clean_text(text)
            
            # Create chunks
            chunks = self._create_chunks(text, file_path, metadata)
            
            logger.info(f"Successfully processed text file: {len(chunks)} chunks created")
            return chunks
            
        except Exception as e:
            logger.error(f"[FAIL] Text processing failed document_id={file_path.stem}")
            raise
    
    def _read_text_file(self, file_path: Path) -> str:
        """Read plain text file with encoding detection"""
        encodings = ['utf-8', 'latin-1', 'cp1252', 'ascii']
        
        for encoding in encodings:
            try:
                return file_path.read_text(encoding=encoding)
            except (UnicodeDecodeError, UnicodeError):
                continue
        
        # Binary fallback
        return file_path.read_bytes().decode('utf-8', errors='ignore')
    
    def _clean_text(self, text: str) -> str:
        """Clean and normalize text"""
        # Remove excessive whitespace
        text = re.sub(r'\s+', ' ', text)
        # Normalize line breaks
        text = re.sub(r'\n{3,}', '\n\n', text)
        return text.strip()
    
    def _create_chunks(self, text, file_path, metadata):
        return make_chunks(text, "text", source_type="text", file_name=file_path.name)
