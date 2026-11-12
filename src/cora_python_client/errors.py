"""Exceptions for Cora integration failures."""

from dataclasses import dataclass
from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from cora_python_client import CoraRecord


class CoraError(Exception):
    """Base exception for Cora integration failures."""

    def __str__(self) -> str:
        return f"{type(self).__name__}: {super().__str__()}"


class CoraTransportError(CoraError):
    """The request could not complete, for example due to a connection failure."""


class CoraConnectionError(CoraError):
    """The Cora deployment could not be reached or its API root is invalid."""


class CoraUploadError(CoraError):
    """Binary data upload failed after its binary record was created."""

    def __init__(
        self,
        message: str,
        binary_record: "CoraRecord",
        status: int | None = None,
    ) -> None:
        self.binary_record = binary_record
        self.message = message
        self.status = status
        super().__init__(message)

    def __str__(self) -> str:
        if self.status is None:
            return super().__str__()
        return f"{type(self).__name__} (HTTP {self.status}): {self.message}"


@dataclass
class CoraHTTPError(CoraError):
    """Cora returned an unsuccessful HTTP response."""

    code: int
    message: str

    def __str__(self) -> str:
        return f"{type(self).__name__} (HTTP {self.code}): {self.message}"


class CoraAuthenticationError(CoraHTTPError):
    """Authentication failed or credentials are required."""


class CoraAuthorizationError(CoraHTTPError):
    """The authenticated user lacks permission for the operation."""


class CoraNotFoundError(CoraHTTPError):
    """The requested resource does not exist."""


class CoraConflictError(CoraHTTPError):
    """The operation conflicts with the current resource state."""


class CoraValidationError(CoraError):
    """A data group failed validation, independently of request failures."""

    def __init__(self, errors: list[str]) -> None:
        self.errors = list(errors)
        message = "; ".join(self.errors) or "Data group failed validation"
        super().__init__(message)
