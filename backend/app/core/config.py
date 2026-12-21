"""Centralised, environment-driven configuration (Pydantic Settings)."""

from functools import lru_cache
from typing import Literal

from pydantic import Field, field_validator, model_validator
from pydantic_settings import BaseSettings, SettingsConfigDict

INSECURE_SECRET_KEYS = {"", "dev-only-change-me", "changeme", "secret"}


class Settings(BaseSettings):
    """Application settings. Every value can be set via environment variables.

    Safe development defaults are provided for local use only. In production
    (APP_ENV=production) an insecure SECRET_KEY or DEBUG=true fails fast at
    startup instead of silently running with unsafe defaults.
    """

    model_config = SettingsConfigDict(env_file=".env", env_file_encoding="utf-8", extra="ignore")

    APPLICATION_NAME: str = "VANTAGE API"
    APPLICATION_VERSION: str = "1.0.0"
    API_VERSION: str = "v1"
    BUILD_ID: str = "dev"
    APP_ENV: Literal["development", "test", "production"] = "development"
    DEBUG: bool = False
    API_PREFIX: str = "/api/v1"
    SECRET_KEY: str = "dev-only-change-me"
    DATABASE_URL: str = "sqlite:///./vantage.db"
    DATABASE_ECHO: bool = False
    LOG_LEVEL: str = "INFO"
    LOG_JSON: bool = False
    CORS_ORIGINS: list[str] = Field(default_factory=list)
    ALLOWED_HOSTS: list[str] = Field(default_factory=list)
    ENABLE_DOCS: bool | None = None
    MAX_REQUEST_SIZE_BYTES: int = 1_000_000
    # Phase 2 data-engine settings.
    ENABLED_DATA_PROVIDERS: list[str] = Field(default_factory=lambda: ["manual_import", "yahoo"])
    YAHOO_CHART_BASE_URL: str = "https://query1.finance.yahoo.com"
    PROVIDER_HTTP_TIMEOUT_SECONDS: float = 15.0
    DATA_ANOMALY_MOVE_PCT: float = 25.0
    DATA_IMPORT_MAX_ROWS: int = 100_000

    @field_validator("CORS_ORIGINS", "ALLOWED_HOSTS", "ENABLED_DATA_PROVIDERS", mode="before")
    @classmethod
    def _split_csv(cls, value: object) -> object:
        if isinstance(value, str):
            return [item.strip() for item in value.split(",") if item.strip()]
        return value

    @model_validator(mode="after")
    def _production_safety(self) -> "Settings":
        if self.APP_ENV == "production":
            if self.SECRET_KEY.strip().lower() in INSECURE_SECRET_KEYS:
                raise ValueError(
                    "SECRET_KEY must be set to a strong value in production "
                    "(refusing insecure development default)."
                )
            if self.DEBUG:
                raise ValueError("DEBUG must be false in production.")
        return self

    @property
    def is_production(self) -> bool:
        return self.APP_ENV == "production"

    @property
    def docs_enabled(self) -> bool:
        """Interactive docs on unless disabled; off by default in production."""
        if self.ENABLE_DOCS is not None:
            return self.ENABLE_DOCS
        return not self.is_production


@lru_cache(maxsize=1)
def get_settings() -> Settings:
    return Settings()
