"""Application/domain exception types mapped to the standard error envelope."""

from typing import Any


class AppError(Exception):
    """Base application error. Message is client-safe; details must be sanitised."""

    code: str = "APPLICATION_ERROR"
    status_code: int = 500

    def __init__(
        self,
        message: str | None = None,
        *,
        code: str | None = None,
        status_code: int | None = None,
        details: Any = None,
    ) -> None:
        self.message = message or "An application error occurred."
        if code:
            self.code = code
        if status_code:
            self.status_code = status_code
        self.details = details
        super().__init__(self.message)


class NotFoundError(AppError):
    code = "RESOURCE_NOT_FOUND"
    status_code = 404

    def __init__(self, message: str = "Resource not found.", **kwargs: Any) -> None:
        super().__init__(message, **kwargs)


class DatabaseUnavailableError(AppError):
    code = "DATABASE_ERROR"
    status_code = 503

    def __init__(self, message: str = "Database unavailable.", **kwargs: Any) -> None:
        super().__init__(message, **kwargs)
