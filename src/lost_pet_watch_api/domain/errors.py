"""Errors callers can handle without importing HTTP or parsing libraries."""


class TassoError(Exception):
    """Base exception for TASSO operations."""


class TassoValidationError(TassoError, ValueError):
    """A search or identifier is invalid."""


class TassoConnectionError(TassoError):
    """The remote service could not be reached or returned an error."""


class TassoTimeoutError(TassoConnectionError):
    """A request exceeded its deadline."""


class TassoRateLimitError(TassoConnectionError):
    """The server requested a pause before another request."""

    def __init__(self, retry_after: float = 60) -> None:
        super().__init__("TASSO temporarily limited requests")
        self.retry_after = retry_after


class TassoParseError(TassoError):
    """The response no longer matches the observed website contract."""


class TassoNotFoundError(TassoError):
    """The requested public notice is no longer available."""
