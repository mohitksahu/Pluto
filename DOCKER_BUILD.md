# Pluto on Docker Compose

Use Docker Desktop in Linux container mode or a Docker Engine and Compose release supporting volume subpaths.
Tested with Engine 29.10.2 and Compose 5.8.1.
Run commands in the directory containing `compose.yaml`. No host Python, Node,
Ollama or Qdrant installation is needed.

If upgrading from the previous three-volume setup, follow the migration
instructions below **before** the first start.

## Start and stop

```sh
docker compose up -d
docker compose ps -a
```

The first run builds both application images and downloads several GB of model
weights. Compose waits for the model installer and backend health check even
with `-d`. Follow progress in a second terminal with
`docker compose logs -f model-init backend`. The installer checks the local
model stores before pulling. Both `storage-init` and `model-init` should exit with code 0.

Open [Pluto](http://localhost:5173) and check [API health](http://localhost:5173/health)
and [vector store statistics](http://localhost:5173/api/v1/vector/stats).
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
| backend | FastAPI, CLIP, OCR, Whisper and retrieval | 4 | 3g | BACKEND |
| qdrant | Vector storage and search | 2 | 1g | QDRANT |
| ollama-text | Llama 3.2 1B for text | 4 | 3g | TEXT |
| ollama-vision | Moondream 1.8B for images and PDFs | 4 | 4g | VISION |
| storage-init | Creates volume subdirectories on startup | default | default | fixed |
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

## One volume for all persistent data

Docker Desktop lists **pluto_data** under Volumes. The normal stack uses no
host bind mounts. Each running service sees only its own subdirectories.
`storage-init` creates missing directories without clearing existing files.

```text
pluto_data/
  backend/
    models/             CLIP and Whisper weights
    cache/              backend and Hugging Face caches
    chat_history/       session JSON files
    uploads/            original documents and media
    extracted_images/   images extracted from PDFs
    logs/               application and retrieval logs
  ollama/
    text/               text server settings, manifests and weights
    vision/             vision server settings, manifests and weights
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
`docker compose up -d`. For a slow first CLIP download check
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
