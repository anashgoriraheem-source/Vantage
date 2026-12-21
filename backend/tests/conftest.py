"""Shared fixtures: isolated temp SQLite DB per test session (never dev/prod DB)."""

import pytest
from fastapi.testclient import TestClient

from app.core.config import Settings
from app.main import create_app


@pytest.fixture()
def settings(tmp_path) -> Settings:
    db_file = tmp_path / "test.db"
    return Settings(
        _env_file=None,
        APP_ENV="test",
        DATABASE_URL=f"sqlite:///{db_file.as_posix()}",
        ENABLE_DOCS=True,
    )


@pytest.fixture()
def client(settings) -> TestClient:
    return TestClient(create_app(settings))
