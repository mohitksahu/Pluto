"""PyMuPDF text and embedded image extraction with page attribution."""
import io
from pathlib import Path

import fitz
from PIL import Image

from app.config import settings
from .base_processor import BaseProcessor
from .chunks import chunks
from .image_processor import image_chunks


class PDFProcessor(BaseProcessor):
    def process(self, file_path, metadata=None):
        result = []
        path = Path(file_path)
        folder = settings.data_dir / "extracted_images" / path.parent.name
        folder.mkdir(parents=True, exist_ok=True)
        with fitz.open(path) as doc:
            for number, page in enumerate(doc, 1):
                page_meta = dict(page_number=number, file_name=path.name)
                result.extend(chunks(page.get_text(), "text", source_type="pdf_text", **page_meta))
                for xref in dict.fromkeys(item[0] for item in page.get_images(full=True)):
                    extracted = doc.extract_image(xref)
                    if not extracted:
                        continue
                    with Image.open(io.BytesIO(extracted["image"])) as image:
                        filename = f"{path.stem[:32]}-{number}-{xref}.png"
                        rows = image_chunks(image, source_type="pdf_image",
                                            image_path=str(folder / filename), **page_meta)
                        (folder / filename).write_bytes(rows[0]["image_data"])
                        result.extend(rows)
        return result
