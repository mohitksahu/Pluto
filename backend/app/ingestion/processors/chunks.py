"""Character windows shared by the linear upload processors."""
import uuid


def chunks(text, modality, **metadata):
    size = 512
    overlap = {"audio": 80, "image": 32, "text": 50}[modality]
    text = " ".join(text.split())
    start = 0
    results = []
    while start < len(text):
        end = min(start + size, len(text))
        if end < len(text):
            boundary = text.rfind(" ", end - 80, end)
            if boundary > start:
                end = boundary
        results.append(dict(metadata, chunk_id=str(uuid.uuid4()), modality=modality,
                            content=text[start:end].strip(), chunk_index=len(results)))
        if end == len(text):
            break
        start = end - overlap
    return results
