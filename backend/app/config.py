"""
Configuration settings for the Multimodal RAG System
"""

from pathlib import Path
from typing import List

from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """Application settings loaded from environment variables"""

    # =======================
    # API Keys
    # =======================
    openai_api_key: str = Field(default="", alias="OPENAI_API_KEY")
    twilio_account_sid: str = Field(default="", alias="TWILIO_ACCOUNT_SID")
    twilio_auth_token: str = Field(default="", alias="TWILIO_AUTH_TOKEN")
    twilio_whatsapp_number: str = Field(default="", alias="TWILIO_WHATSAPP_NUMBER")
    whatsapp_recipient_number: str = Field(default="", alias="WHATSAPP_RECIPIENT_NUMBER")
    langsmith_api_key: str = Field(default="", alias="LANGSMITH_API_KEY")
    langsmith_project_name: str = Field(
        default="multimodal-rag-system", alias="LANGSMITH_PROJECT_NAME"
    )

    # =======================
    # Application Metadata
    # =======================
    app_name: str = Field(default="Multimodal RAG System", alias="APP_NAME")
    app_version: str = Field(default="1.0.0", alias="APP_VERSION")
    debug: bool = Field(default=True, alias="DEBUG")
    host: str = Field(default="0.0.0.0", alias="HOST")
    port: int = Field(default=8000, alias="PORT")

    # =======================
    # Base Path
    # =======================
    base_path: Path = Path(__file__).resolve().parent.parent

    # =======================
    # LLM Configuration
    # =======================
    llm_backend: str = Field(default="llama_cpp", alias="LLM_BACKEND")

    llama_cpp_n_gpu_layers: int = Field(default=-1, alias="LLAMA_CPP_N_GPU_LAYERS")
    llama_cpp_main_gpu: int = Field(default=0, alias="LLAMA_CPP_MAIN_GPU")
    llama_cpp_n_ctx: int = Field(default=4096, alias="LLAMA_CPP_N_CTX")
    llama_cpp_n_batch: int = Field(default=512, alias="LLAMA_CPP_N_BATCH")
    llama_cpp_n_threads: int = Field(default=8, alias="LLAMA_CPP_N_THREADS")

    temperature: float = Field(default=0.1, alias="TEMPERATURE")
    max_tokens: int = Field(default=2048, alias="MAX_TOKENS")

    # =======================
    # Audio (Whisper)
    # =======================
    whisper_model_name: str = Field(default="base", alias="WHISPER_MODEL_NAME")

    # =======================
    # Vector Store (Qdrant)
    # =======================
    collection_name: str = Field(default="pluto-rag", alias="COLLECTION_NAME")
    embedding_dimension: int = Field(default=512, alias="EMBEDDING_DIMENSION")
    qdrant_host: str = Field(default="localhost", alias="QDRANT_HOST")
    qdrant_port: int = Field(default=6333, alias="QDRANT_PORT")

    # =======================
    # Retrieval
    # =======================
    max_retrieval_results: int = Field(default=10, alias="MAX_RETRIEVAL_RESULTS")
    similarity_threshold: float = Field(default=0.4, alias="SIMILARITY_THRESHOLD")
    reranking_enabled: bool = Field(default=True, alias="RERANKING_ENABLED")

    # =======================
    # Uploads
    # =======================
    max_upload_size: int = Field(default=100_000_000, alias="MAX_UPLOAD_SIZE")

    allowed_extensions: List[str] = Field(
        default_factory=lambda: [
            "pdf", "doc", "docx", "txt",
            "jpg", "jpeg", "png",
            "mp3", "wav", "flac",
        ]
    )

    # =======================
    # Notifications
    # =======================
    notification_enabled: bool = Field(default=True, alias="NOTIFICATION_ENABLED")
    notification_conflict_threshold: float = Field(
        default=0.3, alias="NOTIFICATION_CONFLICT_THRESHOLD"
    )
    notification_uncertainty_threshold: float = Field(
        default=0.5, alias="NOTIFICATION_UNCERTAINTY_THRESHOLD"
    )

    # =======================
    # Logging
    # =======================
    log_level: str = Field(default="INFO", alias="LOG_LEVEL")

    # =======================
    # Pydantic Settings Config
    # =======================
    model_config = SettingsConfigDict(
        env_file=".env",
        case_sensitive=False,
        extra="allow",
    )

    # =======================
    # Derived Paths
    # =======================
    @property
    def data_dir(self) -> Path:
        return self.base_path / "data"

    @property
    def models_dir(self) -> Path:
        return self.data_dir / "models"

    @property
    def vectorstore_dir(self) -> Path:
        return self.data_dir / "vectorstore"

    @property
    def qdrant_storage_dir(self) -> Path:
        return self.vectorstore_dir / "qdrant_storage"

    @property
    def uploads_dir(self) -> Path:
        return self.data_dir / "uploads"

    @property
    def logs_dir(self) -> Path:
        return self.data_dir / "logs"

    @property
    def cache_dir(self) -> Path:
        return self.data_dir / "cache"

    @property
    def log_file_path(self) -> Path:
        return self.logs_dir / "application" / "app.log"

    # =======================
    # Directory Bootstrap
    # =======================
    def ensure_directories(self) -> None:
        directories = [
            self.models_dir,
            self.vectorstore_dir,
            self.qdrant_storage_dir,
            self.uploads_dir / "text",
            self.uploads_dir / "images",
            self.uploads_dir / "audio",
            self.uploads_dir / "processed",
            self.logs_dir / "application",
            self.logs_dir / "errors",
            self.cache_dir / "embeddings",
            self.cache_dir / "ocr_results",
            self.cache_dir / "transcriptions",
        ]

        for directory in directories:
            directory.mkdir(parents=True, exist_ok=True)


# Singleton instance
settings = Settings()
settings.ensure_directories()
