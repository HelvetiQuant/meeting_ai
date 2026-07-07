from functools import lru_cache
from pydantic_settings import BaseSettings, SettingsConfigDict
from typing import Literal, Optional


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", extra="ignore")

    # ── App ───────────────────────────────────────────────────────────────────
    APP_ENV: str = "development"
    APP_SECRET_KEY: str = "changeme"
    APP_JWT_ALGORITHM: str = "HS256"
    APP_ACCESS_TOKEN_EXPIRE_MINUTES: int = 60
    APP_REFRESH_TOKEN_EXPIRE_DAYS: int = 30

    # ── Confidential meetings ─────────────────────────────────────────────────
    # Server master key used to wrap per-meeting data keys (envelope encryption).
    # If unset, falls back to APP_SECRET_KEY. Set a strong unique value in prod.
    CONFIDENTIAL_MASTER_KEY: str = ""

    # ── Database strategy ─────────────────────────────────────────────────────
    # "supabase" = cloud only | "local" = SQLite only | "both" = sync mode
    DB_MODE: Literal["supabase", "local", "both"] = "supabase"

    # Supabase / Postgres (cloud)
    SUPABASE_URL: str = ""
    SUPABASE_ANON_KEY: str = ""
    SUPABASE_SERVICE_ROLE_KEY: str = ""
    DATABASE_URL: str = "postgresql+asyncpg://postgres:secret@localhost:5432/postgres"
    DATABASE_SYNC_URL: str = "postgresql://postgres:secret@localhost:5432/postgres"

    # Local SQLite (offline — Android/PC)
    LOCAL_DB_PATH: str = "./mip_local.db"
    LOCAL_DB_URL: str = "sqlite+aiosqlite:///./mip_local.db"

    # ── Multi-tenant org seed IDs ─────────────────────────────────────────────
    ORG_DEFAULT_ID: str = "00000000-0000-0000-0000-000000000001"
    ORG_NATALIA_ID: str = "00000000-0000-0000-0000-000000000002"

    # ── Redis ─────────────────────────────────────────────────────────────────
    REDIS_URL: str = "redis://localhost:6379/0"
    CELERY_BROKER_URL: str = "redis://localhost:6379/1"
    CELERY_RESULT_BACKEND: str = "redis://localhost:6379/2"

    # ── Neo4j ─────────────────────────────────────────────────────────────────
    NEO4J_URI: str = "bolt://localhost:7687"
    NEO4J_USER: str = "neo4j"
    NEO4J_PASSWORD: str = "mip_neo4j_secret"

    # ── OpenAI ────────────────────────────────────────────────────────────────
    OPENAI_API_KEY: str = ""
    OPENAI_MODEL_CHAT: str = "gpt-4o"
    OPENAI_MODEL_EMBEDDING: str = "text-embedding-3-small"

    # Whisper model 1 — OpenAI API (cloud, fast, accurate)
    OPENAI_WHISPER_API_MODEL: str = "whisper-1"

    # Whisper model 2 — local (offline, private, no API cost)
    # Options: tiny | base | small | medium | large-v3
    LOCAL_WHISPER_MODEL: str = "base"

    # Which backend to use: "openai_api" | "local_whisper" | "auto"
    # "auto" = openai_api first, fallback to local_whisper on error/offline
    TRANSCRIPTION_BACKEND: Literal["openai_api", "local_whisper", "auto"] = "auto"

    # ── Local LLM fallback ────────────────────────────────────────────────────
    LOCAL_LLM_ENABLED: bool = False
    LOCAL_LLM_BASE_URL: str = "http://localhost:11434/v1"
    LOCAL_LLM_MODEL: str = "llama3"

    # ── Speaker engine ────────────────────────────────────────────────────────
    SPEAKER_SIMILARITY_THRESHOLD_HIGH: float = 0.85
    SPEAKER_SIMILARITY_THRESHOLD_LOW: float = 0.75
    SPEAKER_EMBEDDING_DIM: int = 192

    # ── Google / Gmail ────────────────────────────────────────────────────────
    GOOGLE_CLIENT_ID: str = ""
    GOOGLE_CLIENT_SECRET: str = ""
    GOOGLE_REDIRECT_URI: str = "http://localhost:8000/integrations/google/callback"

    # ── Microsoft Graph ───────────────────────────────────────────────────────
    MICROSOFT_CLIENT_ID: str = ""
    MICROSOFT_CLIENT_SECRET: str = ""
    MICROSOFT_TENANT_ID: str = ""

    # ── Slack ─────────────────────────────────────────────────────────────────
    SLACK_BOT_TOKEN: str = ""
    SLACK_SIGNING_SECRET: str = ""

    # ── Observability ─────────────────────────────────────────────────────────
    OTEL_EXPORTER_OTLP_ENDPOINT: str = "http://localhost:4317"
    PROMETHEUS_ENABLED: bool = True

    # ── Storage ───────────────────────────────────────────────────────────────
    UPLOAD_DIR: str = "/tmp/mip/uploads"
    MAX_UPLOAD_SIZE_MB: int = 500

    @property
    def active_database_url(self) -> str:
        """Return the correct async DB URL based on DB_MODE."""
        if self.DB_MODE == "local":
            return self.LOCAL_DB_URL
        return self.DATABASE_URL

    @property
    def is_supabase(self) -> bool:
        return self.DB_MODE in ("supabase", "both")

    @property
    def is_local_db(self) -> bool:
        return self.DB_MODE in ("local", "both")


@lru_cache()
def get_settings() -> Settings:
    return Settings()


settings = get_settings()
