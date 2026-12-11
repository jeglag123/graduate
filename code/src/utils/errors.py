"""Exceptions shared across the platform."""


class AcademicPlatformError(Exception):
    """Base exception for expected platform failures."""


class ValidationError(AcademicPlatformError):
    """Raised when input does not satisfy a public interface contract."""


class SerializationError(AcademicPlatformError):
    """Raised when a model cannot be serialized or deserialized."""


class ApiRequestError(AcademicPlatformError):
    """Raised when an academic API request fails."""


class RateLimitError(ApiRequestError):
    """Raised when an academic API remains rate-limited after retries."""


class ApiTimeoutError(ApiRequestError):
    """Raised when an academic API request times out after retries."""
