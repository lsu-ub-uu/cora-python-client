"""Exceptions for Cora integration failures."""

from dataclasses import dataclass


class CoraError(Exception):
    """Base exception for Cora integration failures."""


class TransportError(CoraError):
    """The request could not complete, for example due to a connection failure."""


@dataclass
class CoraHTTPError(CoraError):
    """Cora returned an unsuccessful HTTP response."""

    code: int
    message: str


class AuthenticationError(CoraHTTPError):
    """Authentication failed or credentials are required."""


class AuthorizationError(CoraHTTPError):
    """The authenticated user lacks permission for the operation."""


class NotFoundError(CoraHTTPError):
    """The requested resource does not exist."""


class ConflictError(CoraHTTPError):
    """The operation conflicts with the current resource state."""


class ValidationError(CoraError):
    """A data group failed validation, independently of request failures."""

    def __init__(self, errors: list[str]) -> None:
        self.errors = list(errors)
        message = "; ".join(self.errors) or "Data group failed validation"
        super().__init__(message)
