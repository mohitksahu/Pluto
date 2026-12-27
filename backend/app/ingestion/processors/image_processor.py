"""Extract readable text and visual evidence using the same path for PDFs and images."""
import io
from pathlib import Path

import pytesseract
from PIL import Image, ImageOps
from pydantic import BaseModel, Field

from app.services.linear_models import generate
from .base_processor import BaseProcessor
from .chunks import chunks


class Description(BaseModel):
    description: str = Field(min_length=1)


def image_chunks(image, **metadata):
    image = ImageOps.exif_transpose(image).convert("RGB")
    ocr = pytesseract.image_to_string(image, timeout=60).strip()
    image.thumbnail((1536, 1536))
    buf = io.BytesIO()
    image.save(buf, format="PNG")
    png = buf.getvalue()
    description = generate(
        "Describe only directly visible details, objects, colors and relationships. "
        "Report uncertainty for unclear content. Be concise.", {}, Description,
        example={"description": "Visible details here"}, image=png
    ).description
    content = f"OCR: {ocr}\n" if ocr else ""
    return chunks(content + f"Visual description: {description}", "image",
                  image_data=png, **metadata)


class ImageProcessor(BaseProcessor):
    def process(self, file_path, metadata=None):
        with Image.open(file_path) as image:
            return image_chunks(image, file_name=Path(file_path).name, source_type="image")
