"""
Global Configuration for Multimodal RAG System
The agentic pipeline uses Qwen 3.5 and EmbeddingGemma 2.
"""
import os
from pathlib import Path
from typing import List, Optional
from pydantic_settings import BaseSettings
from pydantic import Field


def get_path(env_var: str, default: str) -> Path:
    """Get path from environment variable or default"""
    return Path(os.getenv(env_var, default))


class Settings(BaseSettings):
    """Application settings with VRAM-optimized defaults for RTX 3050 6GB"""

    # ===========================================
    # APPLICATION SETTINGS
    # ===========================================
    app_name: str = "Multimodal RAG System"
    app_version: str = "2.0.0"
    debug: bool = Field(default=True, env="DEBUG")
    host: str = "0.0.0.0"
    port: int = 8000
    log_level: str = Field(default="INFO", env="LOG_LEVEL")

    # ===========================================
    # PATH SETTINGS (Docker compatible)
    # ===========================================
    base_dir: Path = Field(default_factory=lambda: get_path("BASE_DIR", "/app"))
    data_dir: Path = Field(default_factory=lambda: get_path("DATA_DIR", "/app/data"))
    models_dir: Path = Field(default_factory=lambda: get_path("MODELS_DIR", "/app/data/models"))
    upload_dir: Path = Field(default_factory=lambda: get_path("UPLOAD_DIR", "/app/data/uploads"))
    log_file_path: Path = Field(default_factory=lambda: get_path("LOG_FILE_PATH", "/app/data/logs/app.log"))
    chat_history_dir: Path = Field(default_factory=lambda: get_path("CHAT_HISTORY_DIR", "/app/data/chat_history"))

    # ===========================================
    # GPU / VRAM BUDGET (RTX 3050 6GB)
    # ===========================================
    qwen_idle_seconds: int = Field(1800, ge=1)
    gemma_idle_seconds: int = Field(120, ge=1)
    whisper_idle_seconds: int = Field(60, ge=1)
    clip_idle_seconds: int = Field(120, ge=1)
    model_poll_seconds: int = Field(5, ge=1)
    model_call_timeout: int = Field(300, ge=1)
    model_queue_timeout: int = Field(600, ge=1)
    ram_reserve_mib: int = Field(640, ge=0)
    vram_reserve_mib: int = Field(384, ge=0)
    bulk_gpu_enabled: bool = True
    clip_enabled: bool = True
    total_vram_gb: float = 6.0
    vram_buffer_gb: float = 0.5  # Reserve for OS/display

    # Estimates for legacy hardware reporting. Compose keeps embedding and ASR on CPU.
    ollama_vram_gb: float = 4.5
    clip_vram_gb: float = 0.0
    whisper_vram_gb: float = 0.0

    # ===========================================
    # OLLAMA SETTINGS
    # ===========================================
    ollama_host: str = "http://localhost:11434"
    
    ollama_model: str = "qwen3.5:4b"
    ollama_embed_host: Optional[str] = None
    ollama_embedding_model: str = "embeddinggemma-2:740m-bf16"
    
    # Local installs can continue to share one server and probe available models.
    ollama_vision_host: Optional[str] = None
    ollama_vision_model: Optional[str] = None

    ollama_timeout: int = 120
    ollama_num_ctx: int = 8192
    ollama_num_gpu: int = -1  # Auto unless the deployment reserves VRAM for embeddings
    ollama_num_thread: int = 4
    ollama_temperature: float = 0.1
    ollama_top_p: float = 0.9
    ollama_top_k: int = 40
    ollama_repeat_penalty: float = 1.1

    # Fallback llama_cpp settings (not used with Ollama)
    llama_cpp_n_ctx: int = 2048
    llama_cpp_n_threads: int = 4
    llama_cpp_n_gpu_layers: int = 99
    llama_cpp_n_batch: int = 512
    llama_cpp_main_gpu: int = 0

    # ===========================================
    # EMBEDDING SETTINGS
    # ===========================================
    embed_audio_clips: bool = False
    embedding_dimension: int = 512
    embedding_batch_size: int = 32
    embedding_max_length: int = 8192

    # ===========================================
    # WHISPER SETTINGS (Audio Transcription)
    # ===========================================
    whisper_model: str = "small"  # tiny, base, small, medium
    whisper_device: str = "cpu"
    whisper_compute_type: str = "int8"
    whisper_beam_size: int = 5
    whisper_language: str = "en"

    # ===========================================
    # QDRANT SETTINGS
    # ===========================================
    qdrant_host: str = "localhost"
    qdrant_port: int = 6333
    collection_name: str = "pluto_embeddinggemma2_512"
    qdrant_prefer_grpc: bool = False

    # ===========================================
    # RETRIEVAL SETTINGS
    # ===========================================
    # Vector Search
    similarity_threshold: float = 0.35
    
    # Add separate thresholds for different modalities
    text_similarity_threshold: float = 0.35
    image_similarity_threshold: float = 0.35
    audio_similarity_threshold: float = 0.35

    default_top_k: int = 10
    max_top_k: int = 50

    # BM25 Settings
    bm25_enabled: bool = True
    bm25_k1: float = 1.5
    bm25_b: float = 0.75
    bm25_weight: float = 0.3

    # MMR Settings
    mmr_enabled: bool = True
    mmr_lambda: float = 0.7
    mmr_fetch_k: int = 20

    # Multi-Query Settings
    multi_query_enabled: bool = True
    multi_query_count: int = 3

    # Hybrid Search Weights
    dense_weight: float = 0.7
    sparse_weight: float = 0.3
    rerank_weight: float = 0.0

    # Reranking
    reranking_enabled: bool = True
    rerank_model: str = "cross-encoder/ms-marco-MiniLM-L-6-v2"
    rerank_top_k: int = 5

    # ===========================================
    # MULTI-AGENT SETTINGS - rule-based supervisor, shared Ollama workers
    # ===========================================
    agent_max_iterations: int = 5
    agent_timeout: int = 60

    # Agent Types
    enable_retrieval_agent: bool = True
    enable_reasoning_agent: bool = True
    enable_validation_agent: bool = True
    enable_response_agent: bool = True

    # ===========================================
    # CHUNKING SETTINGS
    # ===========================================
    chunk_size: int = 512
    chunk_overlap: int = 30
    min_chunk_size: int = 50

    # ===========================================
    # EVIDENCE & REASONING
    # ===========================================
    confidence_threshold: float = 0.5
    refusal_threshold: float = 0.3
    max_evidence_pieces: int = 5
    conflict_detection_enabled: bool = True

    class Config:
        env_file = ".env"
        env_file_encoding = "utf-8"
        extra = "ignore"

    def ensure_directories(self):
        """Create necessary directories if they don't exist"""
        directories = [
            self.data_dir,
            self.models_dir,
            self.upload_dir,
            self.upload_dir / "text",
            self.upload_dir / "images",
            self.upload_dir / "audio",
            self.upload_dir / "processed",
            self.log_file_path.parent,
            self.chat_history_dir,
            self.data_dir / "logs" / "retrieval",
            self.logs_dir / "application",
            self.logs_dir / "errors",
            self.logs_dir / "retrieval",
            self.cache_dir / "embeddings",
            self.cache_dir / "ocr_results",
            self.cache_dir / "transcriptions",
            self.vectorstore_dir,
            self.qdrant_storage_dir,
        ]
        for directory in directories:
            directory.mkdir(parents=True, exist_ok=True)

    def get_vram_allocation(self) -> dict:
        """Get current VRAM allocation strategy"""
        allocated = self.ollama_vram_gb + self.clip_vram_gb + self.whisper_vram_gb + self.vram_buffer_gb
        return {
            "total_vram_gb": self.total_vram_gb,
            "allocated": {
                "ollama_qwen": self.ollama_vram_gb,
                "legacy_clip": self.clip_vram_gb,
                "whisper_small": self.whisper_vram_gb,
                "buffer": self.vram_buffer_gb,
            },
            "total_allocated": allocated,
            "available": self.total_vram_gb - allocated
        }

    def get_ollama_options(self) -> dict:
        """Get Ollama generation options"""
        return {
            "num_ctx": self.ollama_num_ctx,
            "num_gpu": self.ollama_num_gpu,
            "num_thread": self.ollama_num_thread,
            "temperature": self.ollama_temperature,
            "top_p": self.ollama_top_p,
            "top_k": self.ollama_top_k,
            "repeat_penalty": self.ollama_repeat_penalty,
        }


    @property
    def uploads_dir(self) -> Path:
        """Alias for upload_dir to match expected naming"""
        return self.upload_dir

    @property
    def vectorstore_dir(self) -> Path:
        return self.data_dir / "vectorstore"

    @property
    def qdrant_storage_dir(self) -> Path:
        return self.vectorstore_dir / "qdrant_storage"

    @property
    def logs_dir(self) -> Path:
        return self.data_dir / "logs"

    @property
    def cache_dir(self) -> Path:
        return self.data_dir / "cache"


# Global settings instance
settings = Settings()