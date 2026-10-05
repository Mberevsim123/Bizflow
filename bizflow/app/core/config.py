"""Central application configuration.

All configuration is loaded from environment variables via pydantic-settings.
No os.getenv() calls should exist outside this module.
"""
import os
import json
from functools import lru_cache
from typing import Literal, Optional, List, Union

from pydantic import AliasChoices, Field, PostgresDsn, RedisDsn, SecretStr, field_validator
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """Application settings loaded from environment variables."""

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore",
        case_sensitive=False,
        # Allow environment variables to override .env
        env_prefix="",
    )

    # Application
    app_name: str = Field(default="BizFlow", alias="APP_NAME")
    app_env: Literal["development", "staging", "production", "testing"] = Field(
        default="development", alias="APP_ENV"
    )
    app_debug: bool = Field(default=False, alias="APP_DEBUG")
    app_secret_key: Optional[SecretStr] = Field(default=None, alias="APP_SECRET_KEY")
    app_api_v1_prefix: str = Field(default="/api/v1", alias="APP_API_V1_PREFIX")

    # CORS Security
    cors_allowed_origins: Union[str, List[str]] = Field(
        default_factory=list,
        alias="CORS_ALLOWED_ORIGINS",
    )
    cors_origins: Union[str, List[str]] = Field(
        default=[
            "http://localhost:3000",
            "http://127.0.0.1:3000",
            "http://192.168.1.222:3000",
        ],
        alias="CORS_ORIGINS",
    )

    @field_validator("cors_origins", mode="before")
    @classmethod
    def parse_cors_origins(cls, v: Union[str, List[str]]) -> List[str]:
        """Parse string or JSON list representation of CORS origins."""
        return cls._parse_origin_list(v)

    @field_validator("cors_allowed_origins", mode="before")
    @classmethod
    def parse_legacy_cors_origins(cls, v: Union[str, List[str]]) -> List[str]:
        """Parse legacy CORS_ALLOWED_ORIGINS values."""
        return cls._parse_origin_list(v)

    @staticmethod
    def _parse_origin_list(v: Union[str, List[str]]) -> List[str]:
        if isinstance(v, str):
            if v.startswith("[") and v.endswith("]"):
                return json.loads(v)
            return [i.strip() for i in v.split(",") if i.strip()]
        return v

    @property
    def effective_cors_origins(self) -> List[str]:
        """Resolve CORS origins while preserving the legacy env variable name."""
        return self._parse_origin_list(self.cors_allowed_origins or self.cors_origins)

    # Server
    server_host: str = Field(default="0.0.0.0", alias="SERVER_HOST")
    server_port: int = Field(default=8000, alias="SERVER_PORT")
    server_workers: int = Field(default=1, alias="SERVER_WORKERS")

    # Database
    database_url: Optional[PostgresDsn] = Field(default=None, alias="DATABASE_URL")
    database_pool_size: int = Field(default=20, alias="DATABASE_POOL_SIZE")
    database_max_overflow: int = Field(default=10, alias="DATABASE_MAX_OVERFLOW")
    database_pool_timeout: int = Field(default=30, alias="DATABASE_POOL_TIMEOUT")
    database_echo: bool = Field(default=False, alias="DATABASE_ECHO")

    # Redis
    redis_url: Optional[RedisDsn] = Field(default=None, alias="REDIS_URL")
    redis_pool_size: int = Field(default=50, alias="REDIS_POOL_SIZE")

    # Celery
    celery_broker_url: Optional[str] = Field(default=None, alias="CELERY_BROKER_URL")
    celery_result_backend: Optional[str] = Field(default=None, alias="CELERY_RESULT_BACKEND")
    celery_task_always_eager: bool = Field(default=False, alias="CELERY_TASK_ALWAYS_EAGER")

    # Queueing
    queue_backend: Literal["rabbitmq", "redis", "kafka", "disabled"] = Field(
        default="rabbitmq", alias="QUEUE_BACKEND"
    )
    queue_broker_url: Optional[str] = Field(default=None, alias="QUEUE_BROKER_URL")
    queue_result_backend: Optional[str] = Field(default=None, alias="QUEUE_RESULT_BACKEND")
    queue_task_always_eager: bool = Field(default=False, alias="QUEUE_TASK_ALWAYS_EAGER")

    # Authentication
    access_token_expire_minutes: int = Field(
        default=30, alias="ACCESS_TOKEN_EXPIRE_MINUTES"
    )
    refresh_token_expire_days: int = Field(
        default=7, alias="REFRESH_TOKEN_EXPIRE_DAYS"
    )
    algorithm: str = Field(default="HS256", alias="ALGORITHM")

    # Password Security
    password_min_length: int = Field(default=8, alias="PASSWORD_MIN_LENGTH")
    password_hash_rounds: int = Field(default=12, alias="PASSWORD_HASH_ROUNDS")

    # Rate Limiting
    rate_limit_requests_per_minute: int = Field(
        default=100, alias="RATE_LIMIT_REQUESTS_PER_MINUTE"
    )
    rate_limit_burst: int = Field(default=20, alias="RATE_LIMIT_BURST")

    # Logging
    log_level: Literal["DEBUG", "INFO", "WARNING", "ERROR", "CRITICAL"] = Field(
        default="INFO", alias="LOG_LEVEL"
    )
    log_format: Literal["json", "text"] = Field(default="json", alias="LOG_FORMAT")

    # Email (SMTP)
    smtp_host: Optional[str] = Field(default=None, alias="SMTP_HOST")
    smtp_port: int = Field(default=587, alias="SMTP_PORT")
    smtp_user: Optional[str] = Field(default=None, alias="SMTP_USER")
    smtp_password: Optional[SecretStr] = Field(default=None, alias="SMTP_PASSWORD")
    smtp_tls: bool = Field(default=True, alias="SMTP_TLS")
    smtp_from: str = Field(default="noreply@bizflow.dev", alias="SMTP_FROM")

    # Object Storage
    storage_provider: Literal["local", "s3", "gcs", "azure"] = Field(
        default="local", alias="STORAGE_PROVIDER"
    )
    storage_endpoint: Optional[str] = Field(default=None, alias="STORAGE_ENDPOINT")
    storage_access_key: Optional[SecretStr] = Field(default=None, alias="STORAGE_ACCESS_KEY")
    storage_secret_key: Optional[SecretStr] = Field(default=None, alias="STORAGE_SECRET_KEY")
    storage_bucket: str = Field(default="bizflow-uploads", alias="STORAGE_BUCKET")
    storage_region: str = Field(default="us-east-1", alias="STORAGE_REGION")

    # AI Provider
    ai_provider: Literal["gemini", "openai", "anthropic", "azure"] = Field(
        default="gemini",
        validation_alias=AliasChoices("AI_DEFAULT_PROVIDER", "AI_PROVIDER"),
    )
    ai_api_key: Optional[SecretStr] = Field(default=None, alias="AI_API_KEY")
    ai_model: str = Field(
        default="gemini-3.6-flash",
        validation_alias=AliasChoices("AI_DEFAULT_MODEL", "AI_MODEL"),
    )
    ai_max_tokens: int = Field(default=4096, alias="AI_MAX_OUTPUT_TOKENS")
    ai_temperature: float = Field(default=0.7, alias="AI_TEMPERATURE")
    ai_timeout: int = Field(default=60, alias="AI_TIMEOUT")
    ai_max_retries: int = Field(default=3, alias="AI_MAX_RETRIES")
    ai_retry_base_delay_seconds: float = Field(default=0.25, alias="AI_RETRY_BASE_DELAY_SECONDS")
    ai_retry_max_delay_seconds: float = Field(default=4.0, alias="AI_RETRY_MAX_DELAY_SECONDS")
    ai_provider_max_concurrency: int = Field(default=16, alias="AI_PROVIDER_MAX_CONCURRENCY")
    ai_approval_expiry_minutes: int = Field(default=30, alias="AI_APPROVAL_EXPIRY_MINUTES")


    # AI File & Document Ingestion
    ai_max_file_size_bytes: int = Field(default=52428800, alias="AI_MAX_FILE_SIZE_BYTES")  # 50MB
    ai_allowed_extensions: List[str] = Field(
        default=[
            "pdf", "doc", "docx", "xls", "xlsx", "csv",
            "txt", "json", "xml", "ppt", "pptx", "png", "jpg", "jpeg"
        ],
        alias="AI_ALLOWED_EXTENSIONS",
    )

    # RAG & Vector Embeddings
    ai_embedding_model: str = Field(default="text-embedding-3-small", alias="AI_EMBEDDING_MODEL")
    ai_embedding_dimension: int = Field(default=1536, alias="AI_EMBEDDING_DIMENSION")
    ai_chunk_size: int = Field(default=1000, alias="AI_CHUNK_SIZE")
    ai_chunk_overlap: int = Field(default=150, alias="AI_CHUNK_OVERLAP")
    ai_top_k_retrieval: int = Field(default=5, alias="AI_TOP_K_RETRIEVAL")
    ai_min_similarity_score: float = Field(default=0.65, alias="AI_MIN_SIMILARITY_SCORE")

    # Payment Provider
    payment_provider: Literal["stripe", "paystack", "flutterwave", "monnify", "adyen", "square", "custom"] = Field(
        default="stripe", alias="PAYMENT_PROVIDER"
    )
    payment_api_key: Optional[SecretStr] = Field(default=None, alias="PAYMENT_API_KEY")
    payment_webhook_secret: Optional[SecretStr] = Field(
        default=None, alias="PAYMENT_WEBHOOK_SECRET"
    )
    paystack_secret_key: Optional[SecretStr] = Field(default=None, alias="PAYSTACK_SECRET_KEY")
    paystack_webhook_secret: Optional[SecretStr] = Field(default=None, alias="PAYSTACK_WEBHOOK_SECRET")
    paystack_base_url: str = Field(default="https://api.paystack.co", alias="PAYSTACK_BASE_URL")
    flutterwave_secret_key: Optional[SecretStr] = Field(default=None, alias="FLUTTERWAVE_SECRET_KEY")
    flutterwave_webhook_secret: Optional[SecretStr] = Field(default=None, alias="FLUTTERWAVE_WEBHOOK_SECRET")
    flutterwave_base_url: str = Field(default="https://api.flutterwave.com", alias="FLUTTERWAVE_BASE_URL")
    monnify_api_key: Optional[SecretStr] = Field(default=None, alias="MONNIFY_API_KEY")
    monnify_secret_key: Optional[SecretStr] = Field(default=None, alias="MONNIFY_SECRET_KEY")
    monnify_contract_code: Optional[str] = Field(default=None, alias="MONNIFY_CONTRACT_CODE")
    monnify_webhook_secret: Optional[SecretStr] = Field(default=None, alias="MONNIFY_WEBHOOK_SECRET")
    monnify_base_url: str = Field(default="https://api.monnify.com", alias="MONNIFY_BASE_URL")

    # Observability
    enable_metrics: bool = Field(default=True, alias="ENABLE_METRICS")
    enable_tracing: bool = Field(default=False, alias="ENABLE_TRACING")
    sentry_dsn: Optional[str] = Field(default=None, alias="SENTRY_DSN")
    reliability_source_root: str = Field(default=".", alias="RELIABILITY_SOURCE_ROOT")
    reliability_agent_workspace_root: str = Field(
        default="/tmp/bizflow-reliability-agent",
        alias="RELIABILITY_AGENT_WORKSPACE_ROOT",
    )
    reliability_repo_root: str = Field(default=".", alias="RELIABILITY_REPO_ROOT")
    reliability_pr_workspace_root: str = Field(
        default="/tmp/bizflow-reliability-pr",
        alias="RELIABILITY_PR_WORKSPACE_ROOT",
    )
    reliability_pr_base_branch: str = Field(default="main", alias="RELIABILITY_PR_BASE_BRANCH")
    reliability_pr_remote: str = Field(default="origin", alias="RELIABILITY_PR_REMOTE")
    reliability_pr_push_enabled: bool = Field(default=False, alias="RELIABILITY_PR_PUSH_ENABLED")
    reliability_pr_open_enabled: bool = Field(default=False, alias="RELIABILITY_PR_OPEN_ENABLED")

    # Feature Flags
    enable_ai_assistant: bool = Field(default=False, alias="ENABLE_AI_ASSISTANT")
    enable_advanced_analytics: bool = Field(
        default=False, alias="ENABLE_ADVANCED_ANALYTICS"
    )

    @property
    def is_development(self) -> bool:
        """Check if running in development environment."""
        return self.app_env == "development"

    @property
    def is_testing(self) -> bool:
        """Check if running in testing environment."""
        return self.app_env == "testing"

    @property
    def is_production(self) -> bool:
        """Check if running in production environment."""
        return self.app_env == "production"

    @property
    def effective_queue_broker_url(self) -> Optional[str]:
        """Resolve the broker URL, preserving CELERY_* compatibility."""
        return self.queue_broker_url or self.celery_broker_url

    @property
    def effective_queue_result_backend(self) -> Optional[str]:
        """Resolve the queue result backend, preserving CELERY_* compatibility."""
        return self.queue_result_backend or self.celery_result_backend

    @property
    def queue_tasks_run_eagerly(self) -> bool:
        """Whether queued tasks should execute in-process."""
        return (
            self.queue_task_always_eager
            or self.celery_task_always_eager
            or self.is_testing
            or (self.is_development and self.effective_queue_broker_url is None)
        )


# Fix: Try multiple locations for .env file
def find_env_file() -> str:
    """Find the .env file in multiple locations."""
    possible_paths = [
        ".env",
        "../.env",
        "../../.env",
        os.path.expanduser("~/.bizflow/.env"),
        "/etc/bizflow/.env",
    ]
    
    for path in possible_paths:
        if os.path.exists(path):
            return path
    
    # Check if running in development with .env.example
    if os.path.exists(".env.example"):
        print("WARNING: .env file not found. Using .env.example as fallback.")
        return ".env.example"
    
    return ".env"


@lru_cache
def get_settings() -> Settings:
    """Get cached settings instance.

    Settings are cached to avoid reloading from environment on every call.
    """
    # Attempt to load from .env file
    env_file = find_env_file()
    
    # Create settings with explicit env_file
    return Settings(_env_file=env_file)  # type: ignore[call-arg]


settings = get_settings()


# ============================================
# Validation to ensure critical settings exist
# ============================================
def validate_settings():
    """Validate that critical settings are present."""
    if not settings.app_secret_key:
        raise ValueError(
            "APP_SECRET_KEY is not set! "
            "Please set it in your .env file or environment variables."
        )
    
    if not settings.database_url:
        raise ValueError(
            "DATABASE_URL is not set! "
            "Please set it in your .env file or environment variables."
        )
    
    if not settings.redis_url:
        raise ValueError(
            "REDIS_URL is not set! "
            "Please set it in your .env file or environment variables."
        )


# Run validation on import
validate_settings()
