# Pluto on Docker Compose

Use Docker Desktop in Linux container mode or a Docker Engine and Compose release supporting volume subpaths.
Tested with Engine 29.10.2 and Compose 5.8.1. This Linux stack requires
NVIDIA GPU support in Docker for Qwen and optional bulk embedding. The backend
uses the NVIDIA utility interface to check free VRAM.
Run commands in the directory containing `compose.yaml`. No host Python, Node,
Ollama or Qdrant installation is needed.

If upgrading from the previous three-volume setup, follow the migration
instructions below **before** the first start.

### Upgrading from the single-volume CLIP stack

Run `docker compose up -d --remove-orphans` to replace the former vision
service with the embedding service. The new collection is
`pluto_embeddinggemma2_512`. Existing CLIP vectors in `pluto_multimodal`
cannot be compared with EmbeddingGemma vectors. Re-ingest earlier uploads
into the new collection to query them. Old weights and vectors remain intact.

## Start and stop

```sh
docker compose up -d
docker compose ps -a
```

The first run builds both application images and downloads several GB of model
weights. Compose waits for the model installer even with `-d`. Follow progress
in a second terminal with `docker compose logs -f model-init backend`. The
installer checks the local model stores before pulling. Both `storage-init` and
`model-init` should exit with code 0.

Open [Pluto](http://localhost:5173) and check [API health](http://localhost:5173/health)
and [model status](http://localhost:5173/api/v1/models/status).
Vector statistics require the tab’s `X-Session-Id` header. See [tab isolation and point retention](readme.md#tab-isolation).
In Docker Desktop open Containers and expand **pluto**. There should be five
running services and two completed setup containers. Enable the view of stopped
containers to see the installer. `docker compose ls` shows the project and
`docker compose ps -a` lists its members.

Run `docker compose down` to remove the containers and network. The single
`pluto_data` volume survives. **Adding `-v` permanently deletes all Pluto data.**

## Services and resource limits

| Service | Work | CPU limit | RAM limit | Variable prefix |
| --- | --- | ---: | ---: | --- |
| frontend | Nginx serves React and proxies API calls | 0.5 | 128m | FRONTEND |
| backend | FastAPI, OCR and CPU model workers | 4 | 5g | BACKEND |
| qdrant | Vector storage and search | 2 | 1g | QDRANT |
| ollama-text | Qwen 3.5 4B for text and vision | 4 | 5g | TEXT |
| ollama-embed | EmbeddingGemma 2 BF16 bulk GPU worker | 4 | 3g | EMBED |
| storage-init | Creates volume subdirectories on startup | default | default | fixed |
| model-init | Waits for Ollama at startup and installs missing models | 0.5 | 128m | fixed |

Only the frontend publishes a port, bound to host loopback. All other traffic
uses service names on `pluto_default`. Faster-Whisper Small runs on CPU in int8 mode
and downloads its weights on first use. Transcripts are embedded by default.
Set `EMBED_AUDIO_CLIPS=true` to also embed raw audio for recordings up to
30 seconds whose transcript fits one chunk. Longer recordings use transcript
vectors only. Each Ollama server runs one request at a time.

Set overrides in the repository root `.env`. The frontend and backend
development env files are excluded from the images. Set limits using the
prefixes above with `_CPUS` and `_MEMORY`. For example,

```dotenv
PLUTO_PORT=5173
TEXT_MODEL=qwen3.5:4b
TEXT_CPUS=4
EMBED_MEMORY=3g
BACKEND_MEMORY=5g
```

Run `docker compose up -d` to apply changes. `TEXT_MODEL` must support images and structured output. Larger models can require higher memory limits. The limits
are ceilings. Allow enough Docker VM memory for concurrent workloads and
check actual usage with `docker stats`. If a service exits with code 137,
check Docker memory usage and that service's limit.

### Dynamic model placement

Run one FastAPI process per stack. Its model manager owns both Ollama runners
and separate CPU worker processes. Installing weights does not start inference.
The first request to each model pays for loading it. FastAPI, Qdrant and the
LangGraph workflow remain available after the models unload.

| Model | Default placement | Idle timeout in seconds |
| --- | --- | --- |
| Qwen 3.5 4B text and vision | Ollama GPU, automatic layer placement, 8192 tokens | `QWEN_IDLE_SECONDS=1800` |
| EmbeddingGemma 2 BF16 | CPU for queries and ordinary ingestion | `GEMMA_IDLE_SECONDS=120` |
| Faster-Whisper Small | CPU int8, including segment iteration | `WHISPER_IDLE_SECONDS=60` |
| CLIP ViT-B/32 | Separate CPU vision and text encoders | `CLIP_IDLE_SECONDS=120` |

Use the root `.env` for overrides and run `docker compose up -d`. The old
`compose.gpu.yaml` remains compatible. Remove any explicit `QWEN_GPU_LAYERS=12`
override to use automatic placement. Tesseract runs as a CPU command per image.

- `MODEL_POLL_SECONDS=5` sets the idle and memory check interval. An idle CPU
  process exits to release framework allocations. Ollama receives `keep_alive=0`
  and the manager checks the runner list. Disk weights remain in the volume.
- `RAM_RESERVE_MIB=640` and `VRAM_RESERVE_MIB=384` leave headroom. The backend
  reads Docker VM memory, the container limit and GPU 0. These estimates cannot
  guarantee that every request fits. An unavailable required model returns
  HTTP 503 on synchronous requests. Check the logs before retrying.
- `BULK_GPU_ENABLED=true` lets a cold EmbeddingGemma worker use Ollama for
  documents with four or more chunks if Qwen is absent, chat is idle and at
  least 3000 MiB plus the reserve is free. Otherwise the CPU worker reads the
  same BF16 tensors through a read-only mount. AVX2 CPUs widen individual
  linear operations to FP32. A warm CPU worker stays on CPU.
- `CLIP_ENABLED=true` stores optional compact image features on new Qdrant
  points. Only image candidates with those features activate the text encoder.
  CLIP scores compare CLIP vectors only. Earlier uploads remain searchable
  with Gemma. The first use may download CLIP weights.
- Interactive answers and query embeddings go first. Image understanding,
  transcription and bulk ingestion follow. Ingestion yields between model
  calls. An active native operation can finish safely even if its caller cancels.

Check [model status](http://localhost:5173/api/v1/models/status) for active and
queued calls, last-use times (Unix seconds), memory estimates in MiB and placement.
CPU memory is process RSS. GPU model sizes come from Ollama. Check actual GPU
usage with `docker compose exec ollama-text nvidia-smi`. Inspect lifecycle
events with `docker compose logs -f backend`.

## One volume for all persistent data

Docker Desktop lists **pluto_data** under Volumes. The normal stack uses no
host bind mounts. The backend also reads the embedding directory at `/weights`.
`storage-init` creates missing directories without clearing existing files.

```text
pluto_data/
  backend/
    models/             Whisper and CLIP weights
    cache/              backend and Hugging Face caches
    chat_history/       session JSON files
    uploads/            original documents and media
    extracted_images/   images extracted from PDFs
    logs/               application and retrieval logs
  ollama/
    text/               text server settings, manifests and weights
    embedding/          EmbeddingGemma 2 weights and manifests
    vision/             legacy vision weights on upgraded installations only
  qdrant/
    storage/            live collections and indexes
    snapshots/          database snapshots
  archive/
    qdrant_storage/     previous host database, only if migrated
```

The main application log rotates at 10 MiB with four backups. Docker manages
container console logs separately, capped at three 10 MB files per container.
Image layers contain executables and installed packages. Build caches,
images and console logs are separate from persistent application data.

### Delete all Pluto data

Back up any data you need before running this irreversible command.

```sh
docker compose down -v
```

Alternatively run `docker compose down` and delete **pluto_data** in Docker
Desktop. The next start creates fresh storage and downloads missing weights.
This frees storage inside Docker. The Windows virtual disk may not shrink
immediately. To also remove the two local application images after shutdown,
run `docker image rm pluto-backend:latest pluto-frontend:latest`.

### One-time migration from the previous layout

Skip this on fresh installs and installations already using `pluto_data`.
The previous stack must have `./data`, `pluto_text-models`, `pluto_vision-models`
and `pluto_vectors`. Stop all writers first. Back up any Qdrant snapshots
stored in the old container's writable layer separately.

```sh
docker compose stop
docker compose build backend
docker compose run --rm --no-deps storage-init
docker compose -f compose.yaml -f compose.migrate.yaml run --rm --no-deps migrate
```

Only the migration command mounts the old data read-only. It requires empty
destination directories, preserves symlinks and checks SHA-256 hashes.
If verification fails, keep the original sources and investigate before starting.
After all four verification messages, run `docker compose up -d`. Check both
model lists, chat history, uploads and the vector count before removing the
old volumes and host data. The new stack never deletes old sources on startup.

If a pull fails, check the model tag and network, then rerun
`docker compose up -d`. For a slow first Whisper download check
`docker compose logs backend`.

## Remove Pluto containers, images and volumes in one command

**This permanently deletes `pluto_data`, including all model weights, vectors,
chats, uploads, logs and snapshots.** Back up anything you want to keep.
Run this from the repository root while the Compose files are still present.

```sh
docker compose down --rmi all --volumes --remove-orphans
```

Compose removes the Pluto containers, including orphaned services, and the
project network. It also requests removal of the frontend, backend, Ollama
and Qdrant images. Other containers or tags can keep shared images in Docker.
This command leaves unrelated projects and Docker's build cache alone.

To preview the cleanup without deleting anything, add `--dry-run`.

```sh
docker compose --dry-run down --rmi all --volumes --remove-orphans
```
