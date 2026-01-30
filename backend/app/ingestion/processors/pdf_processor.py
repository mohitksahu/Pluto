import fitz  # PyMuPDF
from app.embeddings.models.multimodal_embedder import MultimodalEmbedder
from app.ingestion.chunking.text_chunker import micro_chunk_text
"""
PDF document processor for text and image extraction
"""
import logging
from pathlib import Path
from typing import List, Dict, Any
import io
import pytesseract

import PyPDF2
from PyPDF2 import PdfReader
from PIL import Image

from app.config import settings

logger = logging.getLogger(__name__)


class PDFProcessor:
    """Processor for PDF documents with text and image extraction"""

    def __init__(self):
        self.supported_extensions = ['.pdf']
        
        # Configure Tesseract for OCR
        if hasattr(settings, 'TESSERACT_PATH') and settings.TESSERACT_PATH:
            pytesseract.pytesseract.tesseract_cmd = settings.TESSERACT_PATH

    def can_process(self, file_path: Path) -> bool:
        """Check if the processor can handle the file"""
        return file_path.suffix.lower() in self.supported_extensions

    def extract_text(self, file_path: Path):
        """
        Extract both text and images from PDF pages using PyMuPDF.
        Returns a list of chunks with embeddings (text chunks and image chunks).
        """
        try:
            logger.info(f"Processing PDF: {file_path}")
            doc = fitz.open(str(file_path))
            metadata = {
                'file_name': file_path.name,
                'file_size': file_path.stat().st_size,
                'pages': doc.page_count,
            }
            embedder = MultimodalEmbedder()
            chunks = []
            chunk_index = 0
            
            for page_num in range(doc.page_count):
                page = doc.load_page(page_num)
                
                # Extract text from page
                text = page.get_text().strip()
                if text:
                    # Check if text needs chunking
                    text_length = len(text)
                    if text_length <= 235:
                        # Single text chunk
                        text_embedding = embedder.embed(text)
                        chunks.append({
                            'type': 'text',
                            'embedding': text_embedding,
                            'text': text,
                            'content': text,
                            'modality': 'text',
                            'source_type': 'pdf',
                            'metadata': {
                                **metadata,
                                'page_number': page_num + 1,
                            },
                            'file_path': str(file_path),
                            'chunk_index': chunk_index,
                            'total_chunks': 1  # Will be updated at the end
                        })
                        chunk_index += 1
                    else:
                        # Multiple text chunks needed
                        logger.info(f"Page {page_num + 1} text exceeds limit ({text_length} chars) — splitting")
                        text_chunks = micro_chunk_text(text, chunk_size=235, chunk_overlap=30)
                        
                        for i, chunk_data in enumerate(text_chunks):
                            text_embedding = embedder.embed(chunk_data['chunk'])
                            chunks.append({
                                'type': 'text',
                                'embedding': text_embedding,
                                'text': chunk_data['chunk'],
                                'content': chunk_data['chunk'],
                                'modality': 'text',
                                'source_type': 'pdf',
                                'metadata': {
                                    **metadata,
                                    'page_number': page_num + 1,
                                },
                                'file_path': str(file_path),
                                'chunk_index': chunk_index,
                                'total_chunks': 1,  # Will be updated at the end
                                'chunk_id': chunk_data['id'],
                                'prev_chunk_id': chunk_data['prev_chunk_id'],
                                'next_chunk_id': chunk_data['next_chunk_id']
                            })
                            chunk_index += 1
                
                # Extract images from page
                image_list = page.get_images(full=True)
                if image_list:
                    logger.info(f"Found {len(image_list)} images on page {page_num + 1}")
                    
                    for img_index, img_info in enumerate(image_list):
                        try:
                            xref = img_info[0]
                            base_image = doc.extract_image(xref)
                            image_bytes = base_image["image"]
                            image_ext = base_image["ext"]
                            
                            # Convert to PIL Image
                            image = Image.open(io.BytesIO(image_bytes))
                            
                            # CRITICAL: Filter out noise (logos, icons, decorative elements)
                            # Only process images >= 200x200 pixels (meaningful diagrams, charts, photos)
                            if image.width < 200 or image.height < 200:
                                logger.debug(f"Skipping small image {img_index} on page {page_num + 1} "
                                           f"({image.width}x{image.height}px - likely logo/icon)")
                                continue
                            
                            logger.info(f"Processing image {img_index} on page {page_num + 1} "
                                       f"({image.width}x{image.height}px)")
                            
                            # Generate visual embedding for the image
                            visual_embedding = embedder.embed(image)
                            
                            # Try OCR on the image
                            ocr_text = ""
                            ocr_confidence = 0
                            try:
                                ocr_text = pytesseract.image_to_string(image).strip()
                                confidence_data = pytesseract.image_to_data(image, output_type=pytesseract.Output.DICT)
                                confidences = [int(conf) for conf in confidence_data['conf'] if conf != '-1']
                                ocr_confidence = sum(confidences) / len(confidences) if confidences else 0
                            except Exception as ocr_error:
                                logger.warning(f"OCR failed for image {img_index} on page {page_num + 1}: {ocr_error}")
                            
                            # Always add visual chunk
                            chunks.append({
                                'type': 'visual',
                                'embedding': visual_embedding,
                                'text': ocr_text if ocr_text else '[IMAGE_VISUAL_EMBEDDING]',
                                'content': ocr_text if ocr_text else '[IMAGE_VISUAL_EMBEDDING]',
                                'modality': 'image',
                                'source_type': 'pdf',
                                'metadata': {
                                    **metadata,
                                    'page_number': page_num + 1,
                                    'image_index': img_index + 1,
                                    'width': image.width,
                                    'height': image.height,
                                    'format': image_ext,
                                    'ocr_confidence': ocr_confidence,
                                    'extraction_type': 'visual'
                                },
                                'file_path': str(file_path),
                                'chunk_index': chunk_index,
                                'total_chunks': 1  # Will be updated at the end
                            })
                            chunk_index += 1
                            
                            # Add OCR chunk if confidence is good
                            if ocr_confidence > 70 and ocr_text:
                                ocr_embedding = embedder.embed(ocr_text)
                                chunks.append({
                                    'type': 'ocr',
                                    'embedding': ocr_embedding,
                                    'text': ocr_text,
                                    'content': ocr_text,
                                    'modality': 'text',
                                    'source_type': 'pdf',
                                    'metadata': {
                                        **metadata,
                                        'page_number': page_num + 1,
                                        'image_index': img_index + 1,
                                        'ocr_confidence': ocr_confidence,
                                        'extraction_type': 'ocr'
                                    },
                                    'file_path': str(file_path),
                                    'chunk_index': chunk_index,
                                    'total_chunks': 1  # Will be updated at the end
                                })
                                chunk_index += 1
                                
                        except Exception as img_error:
                            logger.warning(f"Failed to extract image {img_index} from page {page_num + 1}: {img_error}")
            
            # Update total_chunks for all chunks
            total_chunks = len(chunks)
            for chunk in chunks:
                chunk['total_chunks'] = total_chunks
            
            # Count chunk types for logging
            text_chunks = sum(1 for c in chunks if c.get('type') == 'text')
            visual_chunks = sum(1 for c in chunks if c.get('type') == 'visual')
            ocr_chunks = sum(1 for c in chunks if c.get('type') == 'ocr')
            
            logger.info(f"✅ PDF processed successfully: {total_chunks} total chunks from {doc.page_count} pages")
            logger.info(f"   📝 Text chunks: {text_chunks} | 🖼️ Visual chunks: {visual_chunks} | 🔍 OCR chunks: {ocr_chunks}")
            return chunks
            
        except Exception as e:
            logger.error(f"Failed to process PDF {file_path}: {e}")
            raise Exception(f"PDF processing failed: {str(e)}")

    def extract_pages(self, file_path: Path) -> List[Dict[str, Any]]:
        """
        Extract individual pages as separate chunks (legacy method for compatibility)

        Args:
            file_path: Path to the PDF file

        Returns:
            List of chunk dictionaries
        """
        # Just call extract_text which now returns the full chunk list
        return self.extract_text(file_path)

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