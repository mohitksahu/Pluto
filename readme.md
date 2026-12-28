# 🪐 Pluto - Multimodal RAG System

<p align="center">
  <img src="https://img.shields.io/badge/Python-3.11+-blue?logo=python" alt="Python">
  <img src="https://img.shields.io/badge/FastAPI-0.104+-green?logo=fastapi" alt="FastAPI">
  <img src="https://img.shields.io/badge/React-18.2+-61DAFB?logo=react" alt="React">
  <img src="https://img.shields.io/badge/LangGraph-0.0.40+-orange" alt="LangGraph">
  <img src="https://img.shields.io/badge/Qdrant-Vector%20DB-red" alt="Qdrant">
  <img src="https://img.shields.io/badge/Version-2.0.0-purple" alt="Version">
</p>

Pluto uses FastAPI, LangGraph, Ollama and Qdrant for multimodal retrieval.
The query API runs the supervisor, retrieval, validation, reasoning and response
agents. Each request has its own LangGraph state and execution history.

### Active pipeline

1. Validate uploads and extract text, PDF pages and embedded images, OCR,
   Qwen visual descriptions or Whisper transcripts. Split into 512-character
   windows with 50 characters of text overlap, 32 for images and 80 for audio.
2. Extract topics and concepts. Index normalized 512-dimensional EmbeddingGemma 2
   vectors in the cosine collection `pluto_embeddinggemma2_512`. Every chunk
   has a text vector. Image chunks also have an image vector. Audio vectors use
   the transcript by default. Set `EMBED_AUDIO_CLIPS=true` to embed raw audio
   for clips up to 30 seconds whose transcript fits in one chunk.
3. Search the user's session with the original question and two paraphrases.
   Encode all three with the SearchQuery prefix and search each named vector.
   Fuse the best dense score (0.35 cutoff) and normalized BM25 score at 70/30, deduplicate
   and use MMR with lambda 0.7 to select up to ten of twenty candidates.
4. Validation weights the three best scores 40/30/30 or averages fewer
   results. Audio scores receive a 10% boost. The quantity bonus is 0.1 per
   excerpt capped at 0.15. Each verified conflicting source pair subtracts 0.1.
5. Below 0.3 the supervisor routes to refusal. From 0.3 up to 0.5 reasoning
   uses cautious extracts. At 0.5 and above Qwen can synthesize an answer from
   verified quotes and check it against them. Conflicts and uncertainty use
   quoted evidence. Missing support produces a refusal at any score.
6. After validation, reasoning uses up to 4,000 evidence characters and five
   recent turns for reference resolution. Each numbered citation maps to a
   source with exact passages in `sources[].quotes`. The response includes
   `gate`, `agent_history`, `documents_retrieved`, `limitations`, `conflict_count`
   and `evidence_score`. Confidence is a retrieval heuristic, zero on refusal.
   Model checks can still make mistakes.

## 🚀 Quick Start

### Option 1: Docker Deployment (Recommended)

Use Docker Desktop with Linux containers or Docker Engine and Compose with volume subpath support. Enable NVIDIA GPU access for Qwen and optional bulk embedding.
For an existing three-volume installation, [migrate first](DOCKER_BUILD.md#one-time-migration-from-the-previous-layout).
For a model upgrade, [read the collection migration note](DOCKER_BUILD.md#upgrading-from-the-single-volume-clip-stack).
For a new installation run from the repository root.

```bash
docker compose up -d
docker compose ps -a
```

Open [Pluto](http://localhost:5173) once the frontend is healthy. First startup
downloads model weights. See the [Docker guide](DOCKER_BUILD.md) for NVIDIA
support, resource limits, persistent storage and troubleshooting.

The single Docker volume `pluto_data` holds models, vectors, uploads, chats,
caches and logs. Run `docker compose down` to retain it. **`docker compose down -v`
permanently deletes all of that data.**

### Option 2: Manual Setup

Use Python 3.11+, Node.js 22, Ollama and Docker for Qdrant. Stop the Compose stack before using the same ports.

Install Tesseract and Ollama with support for EmbeddingGemma 2 BF16.
Pull both models in the Ollama setup section before starting the backend.
Remove legacy CLIP and Llama overrides from the development environment.
Use a new `COLLECTION_NAME` such as `pluto_embeddinggemma2_512`.

#### 1. Backend Setup

```bash
cd backend

# Create virtual environment
python -m venv venv
source venv/bin/activate  # Linux/Mac
# or
.\venv\Scripts\activate   # Windows

# Install dependencies
pip install -r requirements-docker.txt

# Separate CPU runtime for the Ollama BF16 weights on Linux x86-64
python -m venv .gemma
.gemma/bin/pip install -r requirements-gemma.txt
export GEMMA_PYTHON="$PWD/.gemma/bin/python"
export GEMMA_MODEL_DIR="$HOME/.ollama"  # directory containing models/blobs and models/manifests

# Start Qdrant (required)
docker run --rm -d --label com.docker.compose.project=pluto -p 127.0.0.1:6333:6333 qdrant/qdrant:v1.16.3

# Start the backend server
uvicorn app.main:app --host 0.0.0.0 --port 8000 --reload
```

#### 2. Frontend Setup

```bash
cd frontend

# Install dependencies
npm install

# Start development server
npm run dev

# Access at http://localhost:5173
```

#### 3. Ollama Setup

```bash
# Install Ollama (https://ollama.ai)
# Then pull the model
ollama pull qwen3.5:4b
ollama pull embeddinggemma-2:740m-bf16

# Verify it's running
ollama list
```

---

## 📁 Project Structure

```
Pluto/
├── backend/                    # FastAPI backend
│   ├── app/
│   │   ├── api/v1/            # REST API endpoints
│   │   │   └── endpoints/     # ingest, query, session, vector
│   │   ├── graph/             # LangGraph workflow
│   │   │   ├── nodes/         # Graph nodes (retrieval, generation, etc.)
│   │   │   └── agents/        # Multi-agent architecture
│   │   ├── ingestion/         # Document processing
│   │   │   └── processors/    # PDF, image, audio processors
│   │   ├── retrieval/         # Search & retrieval
│   │   │   └── retrievers/    # BM25, hybrid, MMR
│   │   ├── reasoning/         # LLM reasoning
│   │   │   └── llm/           # Ollama integration
│   │   ├── embeddings/        # Legacy embedding adapters
│   │   └── storage/           # Vector store (Qdrant)
│   ├── scripts/               # Utility scripts
│   └── requirements.txt
│
├── frontend/                   # React frontend
│   ├── src/
│   │   ├── components/        # React components
│   │   ├── pages/             # Page components
│   │   ├── services/          # API clients
│   │   └── styles/            # Tailwind styles
│   └── package.json
│
├── config/                     # Configuration files
│   ├── backend.yaml
│   ├── frontend.yaml
│   └── models.yaml
│
└── compose.yaml         # Docker orchestration
```

---

## 🔌 API Endpoints

| Method | Endpoint | Description |
| --- | --- | --- |
| POST | `/api/v1/ingest/file` | Multipart upload with file and optional user_id |
| POST | `/api/v1/ingest/batch` | Multiple files in the same session |
| POST | `/api/v1/query/` | JSON with query and optional user_id |
| GET | `/api/v1/session/info` | Session topics and chat metadata |
| DELETE | `/api/v1/session/clear` | Clear session history and vectors |
| GET | `/api/v1/vector/stats` | Counts for the calling tab |
| POST | `/api/v1/retrieval/search` | Search the current tab with a JSON query |
| GET | `/api/v1/files` | List uploads in this tab |
| GET | `/api/v1/documents/{doc_id}` | Look up a document or chunk by ID |
| GET | `/api/v1/session/history` | Recent chat turns for the tab |

### Tab isolation

Send one nonblank `X-Session-Id` header with each data request. Missing, empty
and duplicate values return HTTP 400. The server ignores session IDs supplied
in JSON, multipart fields or query parameters. A document outside the session
returns HTTP 404. The optional user partition defaults to `local`.

The browser keeps one UUID in `sessionStorage` under `pluto_session_id`.
Reloads keep it. New tabs get independent IDs. Planets in one tab share the
same uploaded documents and server history. Opening a new tab starts an
independent workspace. Old localStorage histories are ignored.
Session IDs provide isolation for ordinary browser use. Anyone who knows
another ID can submit it directly, so keep this unauthenticated service local.

At startup and every ten minutes the backend removes Qdrant points without
a session ID or with `created_at` older than 86,400 seconds. Searches exclude
expired points immediately. This policy covers vectors. It does not expire
upload files or chat history.

For the offline canary, install the backend dependencies and run
`python -m scripts.test_session_isolation` from `backend`. This uses FastAPI,
in-memory Qdrant, temporary file storage and simulated model responses.

## ⚙️ Configuration

### Environment Variables

| Variable | Default | Description |
|----------|---------|-------------|
| `QDRANT_HOST` | `localhost` | Qdrant server host |
| `QDRANT_PORT` | `6333` | Qdrant server port |
| `OLLAMA_HOST` | `http://localhost:11434` | Ollama server URL |
| `OLLAMA_MODEL` | `qwen3.5:4b` | LLM model to use |
| `LOG_LEVEL` | `INFO` | Logging verbosity |
| `DEBUG` | `true` | Debug mode |

## 📊 ML Models

| Component | Model | Purpose |
|-----------|-------|---------|
| **Embeddings** | EmbeddingGemma 2 BF16 | Multimodal embeddings |
| **Transcription** | Whisper Small CPU int8 | Audio-to-text |
| **LLM** | Qwen 3.5 4B (8192 tokens) | Language and vision |
| **Reranking** | MMR | Result diversity |
| **BM25** | rank-bm25 | Sparse retrieval |

---

## 🐳 Docker Services

The `pluto` project groups `frontend`, `backend`, `qdrant`, `ollama-text`,
`ollama-embed` and the one-shot `storage-init` and `model-init` services. Only Nginx publishes a
host port. It serves the UI, `/health` and `/api/v1/` on localhost port 5173.

### Manual health checks

Compose does not continuously probe the services or display automatic
healthy/unhealthy status. The backend health endpoint remains available at
`http://localhost:5173/health`; it confirms that FastAPI is responding, but
does not check Ollama or Qdrant. Check each service manually when needed:

```powershell
# Frontend
Invoke-WebRequest -UseBasicParsing http://localhost:5173/ -TimeoutSec 5

# Backend (also available at http://localhost:8000/health in a manual setup)
Invoke-RestMethod http://localhost:5173/health

# Ollama text and embedding services
docker compose exec -T ollama-text ollama list
docker compose exec -T ollama-embed ollama list

# Qdrant readiness
docker compose exec -T backend python -c "import requests; response = requests.get('http://qdrant:6333/readyz', timeout=5); response.raise_for_status(); print(response.text)"
```

In a manual setup, check Ollama with `ollama list` and Qdrant at
`http://localhost:6333/readyz`. Compose waits for Ollama to accept requests
only while its one-shot model installer starts; it does not keep polling for
health afterward.

---

### Model manager

[Model status](http://localhost:5173/api/v1/models/status) shows residency, memory,
last use and queues. Qwen takes GPU priority. CPU workers for EmbeddingGemma 2,
Whisper Small and CLIP start on demand and exit after configurable idle periods.
See [placement and memory settings](DOCKER_BUILD.md#dynamic-model-placement).

## Agent workflow and API checks

After starting Docker Compose, run these commands in PowerShell from the project root.
The first two check model scheduling and agent routing. The third uses simulated
models and in-memory Qdrant. Run the final live check only on an idle stack.
It creates a temporary collection and uses the shared Ollama runners.

```powershell
Get-Content -Raw backend/scripts/test_model_manager.py | docker compose exec -T backend python -
Get-Content -Raw backend/scripts/test_agent_workflow.py | docker compose exec -T backend python -
Get-Content -Raw backend/scripts/test_multimodal.py | docker compose exec -T backend python -
Get-Content -Raw backend/scripts/test_multimodal.py | docker compose exec -T -e LIVE=1 backend python -
```

Add `-e TEST_WAV=/path/inside/container.wav` before `backend` to include spoken audio.

## 🤝 Contributing

1. Fork the repository
2. Create a feature branch (`git checkout -b feature/amazing-feature`)
3. Commit your changes (`git commit -m 'Add amazing feature'`)
4. Push to the branch (`git push origin feature/amazing-feature`)
5. Open a Pull Request

---

## 📝 License

This project is licensed under the MIT License.

---

## 📧 Contact

For questions or support, please open an issue on GitHub.

---

<p align="center">
  Built with ❤️ using FastAPI, React, LangGraph, and Qdrant
</p>

