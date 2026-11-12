import pytest
from xml.etree import ElementTree as ET

from cora_python_client import CoraRecord
from cora_python_client.errors import (
    CoraAuthenticationError,
    CoraAuthorizationError,
    CoraConflictError,
    CoraConnectionError,
    CoraError,
    CoraHTTPError,
    CoraNotFoundError,
    CoraTransportError,
    CoraUploadError,
    CoraValidationError,
)


@pytest.mark.parametrize(
    "error_type", [CoraError, CoraTransportError, CoraConnectionError]
)
def test_error_string_includes_type_and_message(error_type):
    error = error_type("Connection failed")

    assert str(error) == f"{error_type.__name__}: Connection failed"


def test_validation_error_string_includes_type_and_validation_messages():
    error = CoraValidationError(["Missing title", "Invalid language"])

    assert str(error) == "CoraValidationError: Missing title; Invalid language"
    assert error.errors == ["Missing title", "Invalid language"]


def test_validation_error_string_with_no_validation_messages():
    error = CoraValidationError([])

    assert str(error) == "CoraValidationError: Data group failed validation"


def test_upload_error_string_includes_type_status_and_message():
    record = CoraRecord(ET.fromstring("<record />"))
    error = CoraUploadError("Upload failed", binary_record=record, status=500)

    assert str(error) == "CoraUploadError (HTTP 500): Upload failed"
    assert error.binary_record is record
    assert error.status == 500
    assert error.message == "Upload failed"


def test_upload_error_string_without_status():
    record = CoraRecord(ET.fromstring("<record />"))
    error = CoraUploadError("Upload failed", binary_record=record)

    assert str(error) == "CoraUploadError: Upload failed"
    assert error.binary_record is record
    assert error.status is None


@pytest.mark.parametrize(
    ("error_type", "code"),
    [
        (CoraHTTPError, 500),
        (CoraAuthenticationError, 401),
        (CoraAuthorizationError, 403),
        (CoraNotFoundError, 404),
        (CoraConflictError, 409),
    ],
)
def test_http_error_string_includes_type_status_and_message(error_type, code):
    error = error_type(code=code, message="Error message from Cora")

    assert str(error) == (
        f"{error_type.__name__} (HTTP {code}): Error message from Cora"
    )
