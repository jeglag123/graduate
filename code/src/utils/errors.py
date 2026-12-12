"""Exceptions shared across the platform."""


class AcademicPlatformError(Exception):
    """Base exception for expected platform failures."""


class ValidationError(AcademicPlatformError):
    """Raised when input does not satisfy a public interface contract."""


class SerializationError(AcademicPlatformError):
    """Raised when a model cannot be serialized or deserialized."""


class CooperativeStop(AcademicPlatformError):
    """Base class for cooperative cancellation or deadline termination."""


class OperationCancelledError(CooperativeStop):
    """Raised when a cooperative operation observes cancellation."""


class DeadlineExceededError(CooperativeStop):
    """Raised when an operation reaches its absolute deadline."""


class ApiRequestError(AcademicPlatformError):
    """Raised when an academic API request fails."""

    retryable = False


class RateLimitError(ApiRequestError):
    """Raised when an academic API remains rate-limited after retries."""

    retryable = True


class ApiTimeoutError(ApiRequestError):
    """Raised when an academic API request times out after retries."""

    retryable = True
