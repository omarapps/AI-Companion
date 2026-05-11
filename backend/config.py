from __future__ import annotations

import warnings
from typing import Optional

from pydantic_settings import BaseSettings


class AppConfig(BaseSettings):
    APP_NAME: str = "Personal AI Companion"
    APP_VERSION: str = "0.1.0"
    DEBUG: bool = False
    LOG_LEVEL: str = "INFO"
    LOG_FORMAT: str = "json"

    HOST: str = "0.0.0.0"
    PORT: int = 8000
    CORS_ORIGINS: str = "http://localhost:5173,http://localhost:3000"

    OPENAI_API_KEY: Optional[str] = None
    ANTHROPIC_API_KEY: Optional[str] = None
    GOOGLE_API_KEY: Optional[str] = None
    OLLAMA_BASE_URL: str = "http://localhost:11434"

    DEFAULT_MODEL: str = "gpt-4o"
    FALLBACK_CHAIN: str = "gpt-4o,claude-sonnet-4-20250514"
    DEFAULT_TEMPERATURE: float = 0.7
    DEFAULT_MAX_TOKENS: int = 4096

    MAX_MESSAGE_LENGTH: int = 32000
    MAX_HISTORY_MESSAGES: int = 100
    REQUEST_TIMEOUT: int = 120
    MAX_REQUESTS_PER_MINUTE: int = 60

    DATA_DIR: str = "./data"
    LOG_DIR: str = "./data/logs"

    EMBEDDING_MODEL: str = "all-MiniLM-L6-v2"
    CHROMADB_PATH: str = ""
    MEMORY_SEARCH_TOP_K: int = 10
    MEMORY_SIMILARITY_THRESHOLD: float = 0.65
    MEMORY_RECENCY_HALF_LIFE_DAYS: int = 30
    SUMMARIZE_EVERY_N_MESSAGES: int = 20

    WHISPER_PROVIDER: str = "api"
    WHISPER_MODEL: str = "whisper-1"
    WHISPER_LOCAL_MODEL: str = "base"
    WHISPER_DEFAULT_LANGUAGE: str = ""
    MAX_AUDIO_DURATION_SECONDS: int = 300
    MAX_AUDIO_FILE_SIZE_MB: int = 25

    VISION_MODEL: str = "gpt-4o"
    VISION_DETAIL: str = "high"
    MAX_IMAGE_DIMENSION: int = 4096
    MAX_UPLOAD_SIZE_MB: int = 50
    UPLOAD_DIR: str = "./data/uploads"
    UPLOAD_RETENTION_DAYS: int = 30

    EMAIL_PROVIDER: str = "imap"
    EMAIL_IMAP_HOST: str = "imap.gmail.com"
    EMAIL_IMAP_PORT: int = 993
    EMAIL_IMAP_USER: Optional[str] = None
    EMAIL_IMAP_PASSWORD: Optional[str] = None
    EMAIL_CHECK_INTERVAL_MINUTES: int = 10
    EMAIL_MAX_PER_CHECK: int = 20

    CALENDAR_REMINDER_15_MIN: bool = True
    CALENDAR_REMINDER_5_MIN: bool = True

    WATCHED_DIRECTORIES: str = ""
    WATCHED_EXTENSIONS: str = ".pdf,.docx,.txt,.md"

    model_config = {"env_file": ".env", "env_file_encoding": "utf-8"}

    def get_best_model(self) -> tuple[str, str | None]:
        """Return (litellm_model_id, api_key) for the best available provider."""
        if self.OPENAI_API_KEY:
            return ("openai/gpt-4o-mini", self.OPENAI_API_KEY)
        if self.GOOGLE_API_KEY:
            return ("gemini/gemini-2.0-flash-lite", self.GOOGLE_API_KEY)
        if self.ANTHROPIC_API_KEY:
            return ("anthropic/claude-sonnet-4-20250514", self.ANTHROPIC_API_KEY)
        return ("", None)


def validate_config(config: AppConfig) -> list[str]:
    warnings_list: list[str] = []
    errors: list[str] = []

    has_provider = any([
        config.OPENAI_API_KEY,
        config.ANTHROPIC_API_KEY,
        config.GOOGLE_API_KEY,
    ])

    if not has_provider:
        warnings_list.append(
            "No API keys configured. Set at least one of: "
            "OPENAI_API_KEY, ANTHROPIC_API_KEY, GOOGLE_API_KEY"
        )

    if config.OPENAI_API_KEY and not config.OPENAI_API_KEY.startswith("sk-"):
        warnings_list.append("OPENAI_API_KEY doesn't match expected format (sk-...)")

    if config.ANTHROPIC_API_KEY and not config.ANTHROPIC_API_KEY.startswith("sk-ant-"):
        warnings_list.append("ANTHROPIC_API_KEY doesn't match expected format (sk-ant-...)")

    if errors:
        from backend.exceptions import ConfigurationError
        raise ConfigurationError("\n".join(errors))

    return warnings_list
