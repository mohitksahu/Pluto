FROM python:3.11-slim-bookworm
ENV PYTHONUNBUFFERED=1 PYTHONDONTWRITEBYTECODE=1
WORKDIR /app
RUN apt-get update && apt-get install -y --no-install-recommends tesseract-ocr \
    && rm -rf /var/lib/apt/lists/*
COPY requirements-docker.txt .
RUN --mount=type=cache,target=/root/.cache/pip pip install -r requirements-docker.txt && pip check
COPY requirements-gemma.txt .
RUN --mount=type=cache,target=/root/.cache/pip python -m venv /opt/gemma \
    && /opt/gemma/bin/pip install -r requirements-gemma.txt && /opt/gemma/bin/pip check
ENV GEMMA_PYTHON=/opt/gemma/bin/python
COPY app ./app
EXPOSE 8000
HEALTHCHECK --interval=15s --timeout=5s --start-period=15m --retries=4 \
    CMD python -c "from urllib.request import urlopen; urlopen('http://127.0.0.1:8000/health', timeout=4)"
CMD ["uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "8000"]
