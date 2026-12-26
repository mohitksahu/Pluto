# Pluto on Docker Compose

Use Docker Desktop in Linux container mode or Docker Engine with Compose 2.30+.
Run commands in the directory containing `compose.yaml`. No host Python, Node,
Ollama or Qdrant installation is needed.

## Start and stop

```sh
docker compose up -d
docker compose ps -a
```

The first run builds both application images and downloads several GB of model
weights. Compose waits for the model installer and backend health check even
with `-d`. Follow progress in a second terminal with
`docker compose logs -f model-init backend`. The installer checks the local
model stores before pulling. An exit code of 0 is normal for `model-init`.

Open [Pluto](http://localhost:5173) and check [API health](http://localhost:5173/health)
and [vector store statistics](http://localhost:5173/api/v1/vector/stats).
In Docker Desktop open Containers and expand **pluto**. There should be five
running services and one completed installer. Enable the view of stopped
containers to see the installer. `docker compose ls` shows the project and
`docker compose ps -a` lists its members.

Run `docker compose down` to remove the containers and network. Named volumes
and the host data directory survive. Adding `-v` deletes the named volumes,
including the vector database and both Ollama caches.

## Services and resource limits

| Service | Work | CPU limit | RAM limit | Variable prefix |
| --- | --- | ---: | ---: | --- |
| frontend | Nginx serves React and proxies API calls | 0.5 | 128m | FRONTEND |
| backend | FastAPI, CLIP, OCR, Whisper and retrieval | 4 | 3g | BACKEND |
| qdrant | Vector storage and search | 2 | 1g | QDRANT |
| ollama-text | Llama 3.2 1B for text | 4 | 3g | TEXT |
| ollama-vision | Moondream 1.8B for images and PDFs | 4 | 4g | VISION |
| model-init | Installs missing models after both servers are healthy | 0.5 | 128m | fixed |

Only the frontend publishes a port, bound to host loopback. All other traffic
uses service names on `pluto_default`. CLIP runs in the backend using shared
CPU inference sessions. Whisper Base loads on the first audio upload and may
need network access then. Each Ollama server runs one request at a time and
unloads idle weights after two minutes.

Set overrides in the repository root `.env`. The frontend and backend
development env files are excluded from the images. Set limits using the
prefixes above with `_CPUS` and `_MEMORY`. For example,

```dotenv
PLUTO_PORT=5173
TEXT_MODEL=llama3.2:1b
VISION_MODEL=moondream:1.8b
TEXT_CPUS=4
VISION_MEMORY=4g
BACKEND_MEMORY=3g
```

Run `docker compose up -d` to apply changes. Choose a vision-capable model
for `VISION_MODEL`. Larger models can require higher memory limits. The limits
are ceilings. Allow enough Docker VM memory for concurrent workloads and
check actual usage with `docker stats`. If a service exits with code 137,
check Docker memory usage and that service's limit.

### NVIDIA acceleration

The base file supports CPU-only hosts. With NVIDIA GPU support in Docker,
enable GPU access for the text server with

```sh
docker compose -f compose.yaml -f compose.gpu.yaml up -d
```

To keep GPU access with plain `docker compose up -d`, add
`COMPOSE_FILE=compose.yaml;compose.gpu.yaml` to the root `.env` on Windows.
Use a colon between filenames on Linux. Vision runs on CPU to leave the GPU
available for text on 6 GB cards. Run `docker compose exec ollama-text ollama ps`
during inference to check offload.

## Persistence and recovery

- `./data` holds uploads, extracted images, chat history, model caches and logs.
- `pluto_vectors` holds Qdrant storage on Docker's Linux filesystem.
- `pluto_text-models` and `pluto_vision-models` hold the separate Ollama stores.

An older `data/qdrant_storage` bind mount is not imported on startup. For a
compatible, stopped single-node Qdrant installation, back up the source and
copy its collection **only into a fresh, empty volume before starting the backend**.
Never merge collection directories. For a running source use a Qdrant snapshot.

```sh
docker compose up -d --wait qdrant
docker compose exec qdrant ls -A /qdrant/storage/collections
# Continue only if the directory is empty
docker compose stop qdrant
docker compose cp ./data/qdrant_storage/collections/pluto_multimodal qdrant:/qdrant/storage/collections/pluto_multimodal
docker compose up -d
```

If a pull fails, check the model tag and network, then rerun
`docker compose up -d`. For a slow first CLIP download check
`docker compose logs backend`. After a successful download rerun the start
command if the frontend was waiting on an unhealthy backend.
