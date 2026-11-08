import pytest
import requests
from xml.etree import ElementTree as ET

from cora_python_client import (
    CoraAuthenticationError,
    CoraAuthorizationError,
    CoraConflictError,
    CoraHTTPError,
    CoraNotFoundError,
    CoraRecord,
    CoraTransportError,
)

delete_url = "https://delete.example.org/record/someRecordType/someRecordId"


@pytest.fixture
def record_to_delete():
    return CoraRecord(ET.fromstring(f"""<record>
        <actionLinks>
            <delete><url>{delete_url}</url></delete>
        </actionLinks>
    </record>"""))


def test_delete_record_successfully_without_auth(
    requests_mock, cora_client, record_to_delete
):
    requests_mock.delete(
        delete_url,
        status_code=200,
        request_headers={"Accept": "text/plain"},
    )

    result = cora_client.delete_record(record_to_delete)

    assert result is None
    assert "authToken" not in requests_mock.last_request.headers
    assert requests_mock.last_request.body is None


def test_delete_record_successfully_with_auth(
    requests_mock, cora_client_authenticated, record_to_delete
):
    requests_mock.delete(
        delete_url,
        status_code=200,
        request_headers={
            "Accept": "text/plain",
            "authToken": cora_client_authenticated.auth_token,
        },
    )

    result = cora_client_authenticated.delete_record(record_to_delete)

    assert result is None


@pytest.mark.parametrize(
    ("status_code", "error_type"),
    [
        (400, CoraHTTPError),
        (401, CoraAuthenticationError),
        (403, CoraAuthorizationError),
        (404, CoraNotFoundError),
        (409, CoraConflictError),
        (500, CoraHTTPError),
    ],
)
def test_delete_record_raises_error_for_unsuccessful_http_status(
    requests_mock, status_code, error_type, cora_client, record_to_delete
):
    requests_mock.delete(
        delete_url,
        status_code=status_code,
        text="Some error message",
    )

    with pytest.raises(error_type) as error:
        cora_client.delete_record(record_to_delete)

    assert error.value.code == status_code
    assert error.value.message == "Some error message"


def test_delete_record_raises_http_error_with_empty_response_body(
    requests_mock, cora_client, record_to_delete
):
    requests_mock.delete(
        delete_url,
        status_code=500,
        text="",
    )

    with pytest.raises(CoraHTTPError) as error:
        cora_client.delete_record(record_to_delete)

    assert error.value.code == 500
    assert error.value.message == ""


@pytest.mark.parametrize(
    "request_error_type",
    [requests.ConnectionError, requests.ConnectTimeout, requests.ReadTimeout],
)
def test_delete_record_raises_transport_error_for_request_failure(
    requests_mock, request_error_type, cora_client, record_to_delete
):
    request_error = request_error_type("Request failed")
    requests_mock.delete(
        delete_url,
        exc=request_error,
    )

    with pytest.raises(CoraTransportError) as error:
        cora_client.delete_record(record_to_delete)

    assert error.value.__cause__ is request_error


@pytest.mark.parametrize(
    "xml",
    [
        "<record />",
        "<record><actionLinks><delete><url /></delete></actionLinks></record>",
    ],
)
def test_delete_record_raises_error_when_delete_url_is_missing(
    requests_mock, cora_client, xml
):
    record = CoraRecord(ET.fromstring(xml))

    with pytest.raises(ValueError, match="Delete URL not found in action link"):
        cora_client.delete_record(record)

    assert requests_mock.call_count == 1
    assert requests_mock.last_request.url == f"{cora_client.base_url}/rest/"
