"""Domain-layer exceptions (independent of HTTP/ORM)."""


class DomainError(Exception):
    """Base domain rule violation."""

    code = "DOMAIN_ERROR"

    def __init__(self, message: str, *, code: str | None = None) -> None:
        self.message = message
        if code:
            self.code = code
        super().__init__(message)


class DomainNotFoundError(DomainError):
    code = "RESOURCE_NOT_FOUND"

    def __init__(self, message: str = "Domain resource not found.") -> None:
        super().__init__(message)
