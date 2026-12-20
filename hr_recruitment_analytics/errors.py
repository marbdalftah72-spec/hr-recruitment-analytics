"""Domain exceptions for HR Recruitment Analytics."""


class RecruitmentError(Exception):
    """Base class for all domain errors."""


class ValidationError(RecruitmentError):
    """Raised when input data fails validation."""


class NotFoundError(RecruitmentError):
    """Raised when a requested record does not exist."""


class DuplicateError(RecruitmentError):
    """Raised when a unique constraint would be violated."""


class StateError(RecruitmentError):
    """Raised when an operation is invalid for the current state."""


class StorageError(RecruitmentError):
    """Raised when persistence cannot be read or written."""
