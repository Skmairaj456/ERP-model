"""
PP ERP — Application configuration.
Production-safe: env-based; DEBUG=false by default; CORS from CORS_ORIGINS (required in prod).
"""
from functools import lru_cache
from typing import Optional

from pydantic_settings import BaseSettings, SettingsConfigDict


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

    # CORS — production: set CORS_ORIGINS to your frontend origin(s)
    cors_origins: str = ""  # Comma-separated; empty in prod means use CORS_ORIGINS env

    # Events (RabbitMQ)
    amqp_url: Optional[str] = None

    # Auth
    secret_key: str = "change-me-in-production-use-long-random-string"
    algorithm: str = "HS256"
    access_token_expire_minutes: int = 60

    # Multi-tenant
    tenant_header_slug: str = "X-Tenant-Slug"
    tenant_header_id: str = "X-Tenant-ID"
    default_tenant_slug: Optional[str] = None
    default_tenant_id: Optional[str] = None

    @property
    def cors_origins_list(self) -> list[str]:
        if not self.cors_origins or not self.cors_origins.strip():
            return ["*"] if self.debug else []
        return [o.strip() for o in self.cors_origins.split(",") if o.strip()]


@lru_cache
def get_settings() -> Settings:
    return Settings()
