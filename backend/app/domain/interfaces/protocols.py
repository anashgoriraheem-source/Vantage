"""Domain-facing protocols (structural interfaces; no ORM/HTTP imports)."""

from typing import Protocol


class DatabaseHealthChecker(Protocol):
    """Reports dependency health without exposing connection details."""

    def check(self) -> bool:
        """Return True when the database answers a trivial probe."""
        ...
