from functools import lru_cache
from pathlib import Path

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """Application settings loaded from environment variables or a .env file."""

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore",
    )

    app_name: str = "Chat with PDF RAG"
    app_version: str = "0.2.0"
    environment: str = "development"
    debug: bool = False

    host: str = "0.0.0.0"
    port: int = 8000

    # CORS (comma-separated origins via env, e.g. "http://localhost:3000,https://app.example.com")
    cors_allow_origins: str = "*"

    # Logging
    log_level: str = "INFO"
    log_json: bool = True

    # Uploads
    upload_dir: Path = Path("uploads")
    max_upload_bytes: int = 20 * 1024 * 1024  # 20 MB

    # Text splitting
    chunk_size: int = 1000
    chunk_overlap: int = 200

    # Embeddings
    embedding_model_name: str = "sentence-transformers/all-MiniLM-L6-v2"

    # Vector store
    chroma_persist_dir: Path = Path("chroma_db")
    chroma_collection_name: str = "pdf_documents"
    similarity_search_k: int = 4

    # LLM (Groq)
    groq_api_key: str = ""
    groq_model: str = "llama-3.3-70b-versatile"
    llm_temperature: float = 0.0

    # Conversation memory
    max_history_messages: int = 10  # most recent messages kept per session

    @property
    def cors_origins(self) -> list[str]:
        """Parse the comma-separated CORS origins string into a list."""
        return [origin.strip() for origin in self.cors_allow_origins.split(",") if origin.strip()]


@lru_cache
def get_settings() -> Settings:
    """Return a cached Settings instance so the env file is parsed only once."""
    return Settings()


settings = get_settings()
