"""
Image processor with OCR capabilities using Tesseract
"""
import logging
from pathlib import Path
from typing import List, Dict, Any

import pytesseract
from PIL import Image
import cv2
import numpy as np

from app.config import settings

logger = logging.getLogger(__name__)


class ImageProcessor:
    """Processor for image files with OCR"""

    def __init__(self):
        self.supported_extensions = ['.png', '.jpg', '.jpeg', '.bmp', '.tiff', '.tif']

        # Configure Tesseract
        if hasattr(settings, 'TESSERACT_PATH') and settings.TESSERACT_PATH:
            pytesseract.pytesseract.tesseract_cmd = settings.TESSERACT_PATH

    def can_process(self, file_path: Path) -> bool:
        """Check if the processor can handle the file"""
        return file_path.suffix.lower() in self.supported_extensions

    def preprocess_image(self, image: Image.Image) -> Image.Image:
        """
        Preprocess image for better OCR results

        Args:
            image: PIL Image object

        Returns:
            Preprocessed PIL Image
        """
        # Convert to grayscale
        if image.mode != 'L':
            image = image.convert('L')

        # Convert to OpenCV format for processing
        cv_image = cv2.cvtColor(np.array(image), cv2.COLOR_RGB2BGR)

        # Apply noise reduction
        cv_image = cv2.medianBlur(cv_image, 3)

        # Apply thresholding for better contrast
        _, cv_image = cv2.threshold(cv_image, 0, 255, cv2.THRESH_BINARY + cv2.THRESH_OTSU)

        # Convert back to PIL
        processed_image = Image.fromarray(cv2.cvtColor(cv_image, cv2.COLOR_BGR2RGB))

        return processed_image

    def extract_text(self, file_path: Path) -> Dict[str, Any]:
        """
        Extract text from image using OCR

        Args:
            file_path: Path to the image file

        Returns:
            Dictionary containing extracted text and metadata
        """
        try:
            logger.info(f"Processing image: {file_path}")

            # Open image
            image = Image.open(file_path)

            # Get basic metadata
            metadata = {
                'width': image.width,
                'height': image.height,
                'mode': image.mode,
                'format': image.format,
                'file_size': file_path.stat().st_size,
            }

            # Preprocess for better OCR
            processed_image = self.preprocess_image(image)

            # Extract text using Tesseract
            text = pytesseract.image_to_string(processed_image)

            # Get confidence data
            confidence_data = pytesseract.image_to_data(processed_image, output_type=pytesseract.Output.DICT)

            # Calculate average confidence
            confidences = [int(conf) for conf in confidence_data['conf'] if conf != '-1']
            avg_confidence = sum(confidences) / len(confidences) if confidences else 0

            result = {
                'content': text.strip(),
                'metadata': metadata,
                'ocr_confidence': avg_confidence,
                'total_chars': len(text.strip()),
                'modality': 'text',
                'source_type': 'image',
                'ocr_data': confidence_data
            }

            logger.info(f"Successfully processed image: {len(text.strip())} characters, confidence: {avg_confidence:.2f}%")
            return result

        except Exception as e:
            logger.error(f"Failed to process image {file_path}: {e}")
            raise Exception(f"Image processing failed: {str(e)}")

    def extract_regions(self, file_path: Path) -> List[Dict[str, Any]]:
        """
        Extract text from different regions of the image

        Args:
            file_path: Path to the image file

        Returns:
            List of region dictionaries with text and coordinates
        """
        try:
            image = Image.open(file_path)
            processed_image = self.preprocess_image(image)

            # Get detailed OCR data
            data = pytesseract.image_to_data(processed_image, output_type=pytesseract.Output.DICT)

            regions = []
            n_boxes = len(data['text'])

            for i in range(n_boxes):
                if int(data['conf'][i]) > 60:  # Only high confidence regions
                    region = {
                        'text': data['text'][i],
                        'confidence': int(data['conf'][i]),
                        'x': data['left'][i],
                        'y': data['top'][i],
                        'width': data['width'][i],
                        'height': data['height'][i],
                        'source_file': str(file_path),
                        'modality': 'text',
                        'source_type': 'image'
                    }
                    regions.append(region)

            return regions

        except Exception as e:
            logger.error(f"Failed to extract regions from image {file_path}: {e}")
            return []

    def get_summary(self, file_path: Path) -> Dict[str, Any]:
        """
        Get a summary of the image without full OCR

        Args:
            file_path: Path to the image file

        Returns:
            Summary dictionary
        """
        try:
            image = Image.open(file_path)

            return {
                'file_name': file_path.name,
                'file_size': file_path.stat().st_size,
                'width': image.width,
                'height': image.height,
                'mode': image.mode,
                'format': image.format,
                'can_process': True
            }

        except Exception as e:
            logger.error(f"Failed to get image summary: {e}")
            return {
                'file_name': file_path.name,
                'file_size': file_path.stat().st_size,
                'can_process': False,
                'error': str(e)
            }