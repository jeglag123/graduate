"""Exceptions shared across the platform."""


class AcademicPlatformError(Exception):
    """Base exception for expected platform failures."""


class ValidationError(AcademicPlatformError):
    """Raised when input does not satisfy a public interface contract."""


class SerializationError(AcademicPlatformError):
    """Raised when a model cannot be serialized or deserialized."""
