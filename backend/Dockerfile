# Backend Dockerfile for Multimodal RAG System
FROM python:3.11-slim

# Set working directory
WORKDIR /app

# Install system dependencies
RUN apt-get update && apt-get install -y \
    build-essential \
    cmake \
    git \
    tesseract-ocr \
    libgl1 \
    libglib2.0-0 \
    && rm -rf /var/lib/apt/lists/*

# Copy requirements first for better caching
COPY requirements.txt .

# Install llama-cpp-python with prebuilt CPU-only wheel first
RUN pip install --no-cache-dir llama-cpp-python==0.2.90 --only-binary=:all: --extra-index-url https://abetlen.github.io/llama-cpp-python/whl/cpu

# Install remaining Python dependencies
RUN pip install --no-cache-dir -r requirements.txt

# Copy application code
COPY . .

# Create necessary directories
RUN mkdir -p /app/data/logs/application \
    /app/data/logs/errors \
    /app/data/logs/retrieval \
    /app/data/logs/langsmith \
    /app/data/cache/embeddings \
    /app/data/cache/ocr_results \
    /app/data/cache/transcriptions \
    /app/data/uploads/audio \
    /app/data/uploads/images \
    /app/data/uploads/text \
    /app/data/uploads/processed \
    /app/data/vectorstore \
    /app/data/chat_history

# Expose port
EXPOSE 8000

# Health check
HEALTHCHECK --interval=30s --timeout=10s --start-period=5s --retries=3 \
    CMD python -c "import requests; requests.get('http://localhost:8000/health')"

# Run the application
CMD ["uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "8000"]
