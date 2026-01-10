"""
PDF document processor for text extraction
"""
import logging
from pathlib import Path
from typing import List, Dict, Any

import PyPDF2
from PyPDF2 import PdfReader

from app.config import settings

logger = logging.getLogger(__name__)


class PDFProcessor:
    """Processor for PDF documents"""

    def __init__(self):
        self.supported_extensions = ['.pdf']

    def can_process(self, file_path: Path) -> bool:
        """Check if the processor can handle the file"""
        return file_path.suffix.lower() in self.supported_extensions

    def extract_text(self, file_path: Path) -> Dict[str, Any]:
        """
        Extract text content from PDF file

        Args:
            file_path: Path to the PDF file

        Returns:
            Dictionary containing extracted text and metadata
        """
        try:
            logger.info(f"Processing PDF: {file_path}")

            with open(file_path, 'rb') as file:
                pdf_reader = PdfReader(file)

                # Extract metadata
                metadata = {
                    'title': pdf_reader.metadata.title or file_path.stem,
                    'author': pdf_reader.metadata.author,
                    'subject': pdf_reader.metadata.subject,
                    'creator': pdf_reader.metadata.creator,
                    'producer': pdf_reader.metadata.producer,
                    'pages': len(pdf_reader.pages),
                    'file_size': file_path.stat().st_size,
                }

                # Extract text from all pages
                text_content = []
                for page_num, page in enumerate(pdf_reader.pages):
                    try:
                        page_text = page.extract_text()
                        if page_text.strip():  # Only add non-empty pages
                            text_content.append({
                                'page_number': page_num + 1,
                                'content': page_text.strip(),
                                'char_count': len(page_text)
                            })
                    except Exception as e:
                        logger.warning(f"Failed to extract text from page {page_num + 1}: {e}")
                        continue

                # Combine all text
                full_text = '\n\n'.join([page['content'] for page in text_content])

                result = {
                    'content': full_text,
                    'metadata': metadata,
                    'pages': text_content,
                    'total_pages': len(text_content),
                    'total_chars': len(full_text),
                    'modality': 'text',
                    'source_type': 'pdf'
                }

                logger.info(f"Successfully processed PDF: {len(text_content)} pages, {len(full_text)} characters")
                return result

        except Exception as e:
            logger.error(f"Failed to process PDF {file_path}: {e}")
            raise Exception(f"PDF processing failed: {str(e)}")

    def extract_pages(self, file_path: Path) -> List[Dict[str, Any]]:
        """
        Extract individual pages as separate chunks

        Args:
            file_path: Path to the PDF file

        Returns:
            List of page dictionaries
        """
        result = self.extract_text(file_path)
        pages = result['pages']

        # Add source metadata to each page
        for page in pages:
            page.update({
                'source_file': str(file_path),
                'modality': 'text',
                'source_type': 'pdf',
                'metadata': result['metadata']
            })

        return pages

    def get_summary(self, file_path: Path) -> Dict[str, Any]:
        """
        Get a summary of the PDF without full text extraction

        Args:
            file_path: Path to the PDF file

        Returns:
            Summary dictionary
        """
        try:
            with open(file_path, 'rb') as file:
                pdf_reader = PdfReader(file)

                return {
                    'file_name': file_path.name,
                    'file_size': file_path.stat().st_size,
                    'pages': len(pdf_reader.pages),
                    'title': pdf_reader.metadata.title,
                    'author': pdf_reader.metadata.author,
                    'can_process': True
                }

        except Exception as e:
            logger.error(f"Failed to get PDF summary: {e}")
            return {
                'file_name': file_path.name,
                'file_size': file_path.stat().st_size,
                'can_process': False,
                'error': str(e)
            }