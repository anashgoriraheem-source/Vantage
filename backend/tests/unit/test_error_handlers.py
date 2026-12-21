"""Unit-test the validation-error sanitiser directly (no Phase-1 POST routes exist)."""

import asyncio

from fastapi.exceptions import RequestValidationError
from starlette.requests import Request

from app.core.config import Settings
from app.main import create_app


def test_validation_handler_sanitises_errors():
    app = create_app(Settings(_env_file=None, APP_ENV="test", ENABLE_DOCS=True))
    handler = app.exception_handlers[RequestValidationError]
    scope = {"type": "http", "method": "POST", "path": "/x", "headers": []}
    request = Request(scope)
    exc = RequestValidationError(
        [{"loc": ("body", "n"), "msg": "Field required", "type": "missing"}], body=None
    )
    response = asyncio.run(handler(request, exc))
    assert response.status_code == 422
    body = response.body.decode()
    assert "VALIDATION_ERROR" in body
    assert "Field required" in body
