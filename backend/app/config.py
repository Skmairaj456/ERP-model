"""
PP ERP — Application configuration.
Production-safe: env-based; DEBUG=false by default; CORS from CORS_ORIGINS (required in prod).
SECRET_KEY must be set (non-default) when DEBUG is false.
"""
from functools import lru_cache
from typing import Optional

from pydantic import model_validator
from pydantic_settings import BaseSettings, SettingsConfigDict

_DEFAULT_SECRET_PLACEHOLDER = "change-me-in-production-use-long-random-string"


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        case_sensitive=False,
        extra="ignore",
    )

    # App
    app_name: str = "PP ERP"
    environment: str = "development"  # development | staging | production
    debug: bool = False  # Production: False. Dev: set DEBUG=true for /docs and permissive CORS.
    log_level: str = "INFO"  # DEBUG | INFO | WARNING | ERROR

    # API
    api_v1_prefix: str = "/api/v1"
    graphql_path: str = "/graphql"

    # Database (PostgreSQL)
    database_url: str = "postgresql+asyncpg://postgres:postgres@localhost:5432/pp_erp"
    database_echo: bool = False
    database_ssl: bool = False  # Set True for Supabase / hosted PostgreSQL (SSL required)

    # CORS — production: set CORS_ORIGINS to your frontend origin(s)
    cors_origins: str = ""  # Comma-separated; empty in prod means use CORS_ORIGINS env

    # Events (RabbitMQ)
    amqp_url: Optional[str] = None

    # Auth
    secret_key: str = _DEFAULT_SECRET_PLACEHOLDER
    algorithm: str = "HS256"
    access_token_expire_minutes: int = 60

    # Multi-tenant
    tenant_header_slug: str = "X-Tenant-Slug"
    tenant_header_id: str = "X-Tenant-ID"
    default_tenant_slug: Optional[str] = None
    default_tenant_id: Optional[str] = None

    # Request ID & observability
    request_id_header: str = "X-Request-ID"

    # Rate limiting (in-memory; 0 = disabled)
    rate_limit_per_minute: int = 0  # e.g. 120; 0 disables

    @model_validator(mode="after")
    def _validate_secret_key_in_production(self) -> "Settings":
        """Refuse to start in production if SECRET_KEY is missing or still the default."""
        if not self.debug and (
            not self.secret_key or self.secret_key.strip() == _DEFAULT_SECRET_PLACEHOLDER
        ):
            raise ValueError(
                "SECRET_KEY must be set to a non-default value when DEBUG is false. "
                "Set SECRET_KEY in your environment or .env."
            )
        return self

    @property
    def cors_origins_list(self) -> list[str]:
        if not self.cors_origins or not self.cors_origins.strip():
            return ["*"] if self.debug else []
        return [o.strip() for o in self.cors_origins.split(",") if o.strip()]


@lru_cache
def get_settings() -> Settings:
    return Settings()
