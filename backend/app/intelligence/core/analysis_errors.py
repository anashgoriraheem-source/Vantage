"""Intelligence-specific errors mapped to the standard error envelope."""

from typing import Any

from app.core.exceptions import AppError


class InsufficientDataError(AppError):
    code = "INSUFFICIENT_DATA"
    status_code = 422

    def __init__(self, message: str, *, details: Any = None) -> None:
        super().__init__(message, details=details)


class BenchmarkMissingError(InsufficientDataError):
    code = "BENCHMARK_MISSING"

    def __init__(self, message: str = "Benchmark instrument/data unavailable.", **kw: Any) -> None:
        super().__init__(message, **kw)
