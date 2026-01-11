"""
Configuration settings for the Multimodal RAG System
"""
import os
from pathlib import Path
from typing import List, Optional

from pydantic import Field
from pydantic_settings import BaseSettings


class Settings(BaseSettings):
    """Application settings loaded from environment variables"""

    # API Keys
    openai_api_key: str = Field("", env="OPENAI_API_KEY")
    twilio_account_sid: str = Field("", env="TWILIO_ACCOUNT_SID")
    twilio_auth_token: str = Field("", env="TWILIO_AUTH_TOKEN")
    twilio_whatsapp_number: str = Field("", env="TWILIO_WHATSAPP_NUMBER")
    whatsapp_recipient_number: str = Field("", env="WHATSAPP_RECIPIENT_NUMBER")
    langsmith_api_key: str = Field("", env="LANGSMITH_API_KEY")
    langsmith_project_name: str = Field("multimodal-rag-system", env="LANGSMITH_PROJECT_NAME")

    # Paths
    chromadb_path: str = Field("data/vectorstore/chromadb", env="CHROMADB_PATH")
    model_download_path: str = Field("data/models", env="MODEL_DOWNLOAD_PATH")

    # Model Configuration
    llm_backend: str = Field("llama_cpp", env="LLM_BACKEND")
    llama_model_name: str = Field("llama-3.1-8b-q4km/models--bartowski--Meta-Llama-3.1-8B-Instruct-GGUF/snapshots/bf5b95e96dac0462e2a09145ec66cae9a3f12067/Meta-Llama-3.1-8B-Instruct-Q4_K_M.gguf", env="LLAMA_MODEL_NAME")
    clip_model_name: str = Field("openai/clip-vit-base-patch32", env="CLIP_MODEL_NAME")
    whisper_model_name: str = Field("base", env="WHISPER_MODEL_NAME")

    # Application Configuration
    app_name: str = Field("Multimodal RAG System", env="APP_NAME")
    app_version: str = Field("1.0.0", env="APP_VERSION")
    debug: bool = Field(True, env="DEBUG")
    host: str = Field("0.0.0.0", env="HOST")
    port: int = Field(8000, env="PORT")

    # Logging
    log_level: str = Field("INFO", env="LOG_LEVEL")
    log_file: str = Field("data/logs/application/app.log", env="LOG_FILE")

    # Upload Configuration
    max_upload_size: int = Field(100000000, env="MAX_UPLOAD_SIZE")  # 100MB
    allowed_extensions: List[str] = Field(
        ["pdf", "doc", "docx", "txt", "jpg", "jpeg", "png", "mp3", "wav", "flac"],
        env="ALLOWED_EXTENSIONS"
    )

    # Vector Store Configuration
    collection_name: str = Field("multimodal_documents", env="COLLECTION_NAME")
    embedding_dimension: int = Field(512, env="EMBEDDING_DIMENSION")

    # Retrieval Configuration
    max_retrieval_results: int = Field(10, env="MAX_RETRIEVAL_RESULTS")
    similarity_threshold: float = Field(0.5, env="SIMILARITY_THRESHOLD")  # Lower for better recall on named entities
    reranking_enabled: bool = Field(True, env="RERANKING_ENABLED")

    # LLM Configuration
    max_tokens: int = Field(2048, env="MAX_TOKENS")
    temperature: float = Field(0.1, env="TEMPERATURE")
    context_window: int = Field(4096, env="CONTEXT_WINDOW")

    # Notification Configuration
    notification_enabled: bool = Field(True, env="NOTIFICATION_ENABLED")
    notification_conflict_threshold: float = Field(0.3, env="NOTIFICATION_CONFLICT_THRESHOLD")
    notification_uncertainty_threshold: float = Field(0.5, env="NOTIFICATION_UNCERTAINTY_THRESHOLD")

    # System Configuration
    python_version: str = Field("3.10", env="PYTHON_VERSION")
    cuda_available: bool = Field(True, env="CUDA_AVAILABLE")

    class Config:
        env_file = ".env"
        case_sensitive = False
        protected_namespaces = ()

    @property
    def base_dir(self) -> Path:
        """Get the base directory of the application (project root)"""
        # From config.py -> app -> backend -> Pluto (root)
        return Path(__file__).parent.parent.parent

    @property
    def data_dir(self) -> Path:
        """Get the data directory (relative to project root)"""
        return self.base_dir / "data"

    @property
    def models_dir(self) -> Path:
        """Get the models directory"""
        return self.data_dir / "models"

    @property
    def vectorstore_dir(self) -> Path:
        """Get the vectorstore directory"""
        return self.data_dir / "vectorstore"

    @property
    def chromadb_dir(self) -> Path:
        """Get the ChromaDB directory"""
        return self.vectorstore_dir / "chromadb"

    @property
    def uploads_dir(self) -> Path:
        """Get the uploads directory"""
        return self.data_dir / "uploads"

    @property
    def logs_dir(self) -> Path:
        """Get the logs directory"""
        return self.data_dir / "logs"

    @property
    def cache_dir(self) -> Path:
        """Get the cache directory"""
        return self.data_dir / "cache"

    @property
    def log_file_path(self) -> Path:
        """Get the full path to the log file"""
        return self.logs_dir / "application" / "app.log"

    def ensure_directories(self):
        """Ensure all necessary directories exist"""
        directories = [
            self.models_dir,
            self.vectorstore_dir,
            self.chromadb_dir,
            self.uploads_dir,
            self.logs_dir,
            self.cache_dir,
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


# Global settings instance
settings = Settings()
settings.ensure_directories()