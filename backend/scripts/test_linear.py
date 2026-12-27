"""Linear FastAPI integration checks. Run in a disposable backend process only."""
import io
import os
from pathlib import Path
import tempfile
from unittest.mock import patch
import uuid

import fitz
import numpy as np
from fastapi.testclient import TestClient
from PIL import Image, ImageDraw, ImageFont
from qdrant_client import QdrantClient

from app.config import settings
from app.ingestion.processors.chunks import chunks
from app.services import linear_models


def test_chunks():
    text = "A" * 1150
    for modality, overlap in [("text", 50), ("image", 32), ("audio", 80)]:
        parts = chunks(text, modality)
        assert all(0 < len(row["content"]) <= 512 for row in parts)
        assert sum(len(row["content"]) for row in parts) == len(text) + overlap * (len(parts) - 1)


def test_ranking():
    from app.retrieval.retrievers.linear_retriever import rerank
    rows = [{"payload": {"modality": "text", "content": str(i)},
             "score": 1 - i * 0.01, "vector": [1, 0] if i != 2 else [0, 1]}
            for i in range(25)]
    rows.append(rows[0])
    ordered = rerank(rows, 25)
    assert len(ordered) == 10
    assert [r["payload"]["content"] for r in ordered[:2]] == ["0", "2"]
    assert len({r["payload"]["content"] for r in ordered}) == 10


def fixture_image():
    image = Image.new("RGB", (480, 200), "white")
    draw = ImageDraw.Draw(image)
    draw.rectangle((120, 10, 350, 110), fill="red")
    draw.text((30, 135), "PLUTO TEST 725", fill="black",
              font=ImageFont.truetype("DejaVuSans.ttf", 42))
    data = io.BytesIO()
    image.save(data, format="PNG")
    return data.getvalue()


def fake_ollama(host, route, **body):
    if route == "show":
        return {"tensors": [{"type": "BF16"}], "capabilities": ["vision"],
                "model_info": {"general.architecture": "embedding_gemma2"}}
    if route == "embed":
        assert body["dimensions"] == 512
        return {"embeddings": [[3, 4] + [0] * 510 + [22] * 256 for _ in body["input"]]}
    assert body["options"]["num_ctx"] == 8192 and body["think"] is False
    replies = {
        "Expansion": '{"paraphrases":["beacon color", "lighthouse color"]}',
        "DocumentInfo": '{"topic":"Lighthouse","concepts":["turquoise"]}',
        "Description": '{"description":"A red rectangle."}',
        "Answer": '{"evidence":[{"source":1,"quote":"turquoise"},{"source":1,"quote":"invented"}],"uncertain":false}',
    }
    return {"message": {"content": replies[body["format"]["title"]]}}


def exercise(client, store, live):
    pair = {"user_id": "alice", "session_id": "demo"}
    headers = {"X-User-ID": "alice", "X-Session-ID": "demo"}

    def upload(name, data, session="demo"):
        response = client.post("/api/v1/ingest/file", data={**pair, "session_id": session},
                               files={"file": (name, data)})
        assert response.status_code == 200, response.text
        item = response.json()
        assert item["indexed"] and item["topic"], item
        print(name, item["indexed"], item["topic"])

    assert client.post("/api/v1/ingest/file", data=pair,
                       files={"file": ("bad.exe", b"test")}).status_code == 400
    upload("beacon.txt", b"The official color of the island lighthouse is turquoise.")
    question = {**pair, "query": "What color is the island lighthouse?"}
    for override in ({"user_id": "charlie"}, {"session_id": "other"}):
        result = client.post("/api/v1/query/", json={**question, **override})
        assert result.status_code == 200 and not result.json()["has_context"], result.text
    response = client.post("/api/v1/query/", json=question)
    assert response.status_code == 200, response.text
    result = response.json()
    assert "turquoise" in result["response"].lower() and "invented" not in result["response"], result
    assert result["sources"][0]["file"] == "beacon.txt", result
    assert client.get("/api/v1/session/info", headers=headers).json()["chat_history"]["turn_count"] == 1
    assert client.get("/api/v1/session/info", headers={**headers, "X-User-ID": "bob"}).json()["chat_history"]["turn_count"] == 0
    print("Grounded answer, citations, user/session isolation and history OK")

    png = fixture_image()
    upload("diagram.png", png, "diagram")
    with fitz.open() as pdf:
        page = pdf.new_page()
        page.insert_text((45, 50), "The observatory was built in 1989.")
        page.insert_image(fitz.Rect(40, 110, 520, 310), stream=png)
        upload("report.pdf", pdf.tobytes(), "report")
    if os.environ.get("TEST_WAV"):
        upload("speech.wav", Path(os.environ["TEST_WAV"]).read_bytes(), "speech")

    records, _ = store.qdrant_client.scroll(store.collection_name, limit=100, with_vectors=True)
    assert any(p.payload["source_type"] == "pdf_image" and p.payload["page_number"] == 1 for p in records)
    assert any(p.payload["source_type"] == "pdf_text" for p in records)
    if os.environ.get("TEST_WAV"):
        assert any(p.payload["modality"] == "audio" for p in records)
    for point in records:
        payload = point.payload
        assert {"user_id","session","source","topic","chunk","modality"} <= payload.keys()
        assert payload["modality"] + "_embedding" in point.vector
        for vector in point.vector.values():
            assert len(vector) == 512 and np.isclose(np.linalg.norm(vector), 1, atol=1e-5)
        if payload["modality"] == "image":
            assert "725" in payload["content"] and "red" in payload["content"].lower(), payload
        if payload["modality"] == "audio":
            if live and settings.embed_audio_clips:
                assert not np.allclose(point.vector["audio_embedding"], point.vector["text_embedding"])
            print("Transcript:", payload["content"])
    print("Verified", len(records), "records, named vectors, OCR and visual descriptions")
    if live:
        unrelated = client.post("/api/v1/query/", json={
            **pair, "query": "What is the lighthouse keeper's telephone number?"
        })
        assert unrelated.status_code == 200 and not unrelated.json()["has_context"], unrelated.text
        print("Unanswerable question refused")
        for session, query, expected in [
            ("diagram", "What color is the rectangle?", "red"),
            ("report", "When was the observatory built?", "1989"),
        ]:
            response = client.post("/api/v1/query/", json={**pair,"session_id":session,"query":query})
            assert expected in response.json()["response"].lower(), response.text
            print(session, response.json()["response"])
        if os.environ.get("AUDIO_QUESTION"):
            reply = client.post("/api/v1/query/", json={
                **pair, "session_id": "speech", "query": os.environ["AUDIO_QUESTION"]
            })
            assert os.environ["AUDIO_EXPECTED"].casefold() in reply.json()["response"].casefold(), reply.text
            print("Audio answer", reply.json()["response"])
    bob = client.delete("/api/v1/session/clear", headers={**headers, "X-User-ID": "bob"})
    assert bob.status_code == 200 and store.get_collection_info()["points_count"] == len(records)


def run():
    test_chunks()
    live = os.environ.get("LIVE") == "1"
    collection = "linear_test_" + uuid.uuid4().hex
    settings.collection_name = collection
    with tempfile.TemporaryDirectory() as tmp:
        settings.data_dir = Path(tmp)
        settings.upload_dir = Path(tmp) / "uploads"
        settings.chat_history_dir = Path(tmp) / "history"
        settings.log_file_path = Path(tmp) / "logs/app.log"
        if not live:
            memory = QdrantClient(":memory:")
            patch("qdrant_client.QdrantClient", return_value=memory).start()
            patch.object(linear_models, "_post", side_effect=fake_ollama).start()
        test_ranking()
        from app.main import app
        from app.storage.vector_store import VectorStore
        store = VectorStore()
        try:
            with TestClient(app) as client:
                exercise(client, store, live)
        finally:
            store.qdrant_client.delete_collection(collection)
    print("PASS", "live" if live else "stubbed Ollama")


if __name__ == "__main__":
    run()
