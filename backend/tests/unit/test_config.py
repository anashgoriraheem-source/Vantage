import pytest
from pydantic import ValidationError

from app.core.config import Settings


def test_production_rejects_default_secret():
    with pytest.raises(ValidationError):
        Settings(_env_file=None, APP_ENV="production", SECRET_KEY="dev-only-change-me")


def test_production_rejects_debug():
    with pytest.raises(ValidationError):
        Settings(_env_file=None, APP_ENV="production", SECRET_KEY="x" * 32, DEBUG=True)


def test_production_ok_with_strong_secret():
    s = Settings(_env_file=None, APP_ENV="production", SECRET_KEY="x" * 32)
    assert s.is_production is True
    assert s.docs_enabled is False


def test_development_defaults_and_docs():
    s = Settings(_env_file=None)
    assert s.APP_ENV == "development"
    assert s.docs_enabled is True
    assert s.APPLICATION_NAME == "VANTAGE API"


def test_csv_parsing_for_cors_and_hosts():
    s = Settings(
        _env_file=None,
        CORS_ORIGINS="https://a.example, https://b.example",
        ALLOWED_HOSTS="api.example.com",
    )
    assert s.CORS_ORIGINS == ["https://a.example", "https://b.example"]
    assert s.ALLOWED_HOSTS == ["api.example.com"]


def test_docs_explicit_override():
    s = Settings(_env_file=None, APP_ENV="production", SECRET_KEY="x" * 32, ENABLE_DOCS=True)
    assert s.docs_enabled is True
