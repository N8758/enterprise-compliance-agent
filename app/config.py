from functools import lru_cache

from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    # ============================================================
    # Application
    # ============================================================

    APP_NAME: str = "Enterprise Compliance Agent"
    APP_ENV: str = "development"
    DEBUG: bool = True

    # ============================================================
    # LLM Providers
    # ============================================================

    PRIMARY_LLM: str = "gemini"
    FALLBACK_LLM: str = "groq"

    # ============================================================
    # Gemini
    # ============================================================

    GEMINI_API_KEY: str = Field(default="")
    GEMINI_MODEL: str = "gemini-2.5-flash"

    # ============================================================
    # Groq
    # ============================================================

    GROQ_API_KEY: str = Field(default="")
    GROQ_MODEL: str = "llama-3.3-70b-versatile"

    # ============================================================
    # Database
    # ============================================================

    DATABASE_URL: str = Field(
        default="sqlite:///./test.db"
    )

    # ============================================================
    # JWT
    # ============================================================

    JWT_SECRET_KEY: str = Field(
        default="test-only-secret-key"
    )

    JWT_ALGORITHM: str = "HS256"

    ACCESS_TOKEN_EXPIRE_MINUTES: int = 60

    # ============================================================
    # RAG
    # ============================================================

    EMBEDDING_MODEL: str = "all-MiniLM-L6-v2"

    TOP_K: int = 5

    SIMILARITY_THRESHOLD: float = 0.55

    # ============================================================
    # Compliance
    # ============================================================

    CONFIDENCE_THRESHOLD: float = 0.60

    # ============================================================
    # FAISS
    # ============================================================

    FAISS_INDEX_PATH: str = (
        "data/indexes/documents.faiss"
    )

    FAISS_METADATA_PATH: str = (
        "data/indexes/metadata.json"
    )

    # ============================================================
    # Pydantic Settings
    # ============================================================

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        case_sensitive=True,
        extra="ignore",
    )


@lru_cache
def get_settings() -> Settings:
    """
    Return cached application settings.
    """

    return Settings()


settings = get_settings()