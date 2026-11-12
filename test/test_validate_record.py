from xml.etree import ElementTree as ET

import pytest
import requests

from cora_python_client import (
    CoraAuthenticationError,
    CoraAuthorizationError,
    CoraConflictError,
    CoraHTTPError,
    CoraNotFoundError,
    CoraTransportError,
    CoraValidationError,
)
from test.test_helper import assert_equal_for_xml_and_xml_string


def test_validate_record_successfully_without_auth(requests_mock, cora_client):
    data_group = ET.fromstring("<someGroup><title>Some title</title></someGroup>")
    requests_mock.post(
        f"{cora_client.rest_url}/record/workOrder",
        text="<record><data><validationResult><valid>true</valid></validationResult></data></record>",
        request_headers={
            "Content-Type": "application/vnd.cora.workorder+xml",
            "Accept": "application/vnd.cora.record+xml",
        },
    )

    result = cora_client.validate_record(data_group, record_type="someRecordType")

    assert result is None
    assert "authToken" not in requests_mock.last_request.headers
    assert_equal_for_xml_and_xml_string(
        ET.fromstring(requests_mock.last_request.body),
        """<workOrder>
            <order><validationOrder>
                <recordInfo>
                    <dataDivider><linkedRecordType>system</linkedRecordType>
                        <linkedRecordId>divaData</linkedRecordId></dataDivider>
                    <validationType><linkedRecordType>validationType</linkedRecordType>
                        <linkedRecordId>validationOrder</linkedRecordId></validationType>
                </recordInfo>
                <recordType><linkedRecordType>recordType</linkedRecordType>
                    <linkedRecordId>someRecordType</linkedRecordId></recordType>
                <validateLinks>false</validateLinks>
                <metadataToValidate>new</metadataToValidate>
            </validationOrder></order>
            <record><someGroup><title>Some title</title></someGroup></record>
        </workOrder>""",
    )


def test_validate_record_successfully_with_auth(
    requests_mock, cora_client_authenticated
):
    data_group = ET.fromstring("<someGroup />")
    requests_mock.post(
        f"{cora_client_authenticated.rest_url}/record/workOrder",
        text="<record><data><validationResult><valid>true</valid></validationResult></data></record>",
        request_headers={
            "Content-Type": "application/vnd.cora.workorder+xml",
            "Accept": "application/vnd.cora.record+xml",
            "authToken": cora_client_authenticated.auth_token,
        },
    )

    assert (
        cora_client_authenticated.validate_record(
            data_group, record_type="someRecordType"
        )
        is None
    )


def test_validate_record_raises_multiple_validation_errors(requests_mock, cora_client):
    data_group = ET.fromstring("<someGroup />")
    requests_mock.post(
        f"{cora_client.rest_url}/record/workOrder",
        text="""<record><data><validationResult>
            <valid>false</valid>
            <errorMessages>
                <errorMessage>Title is required</errorMessage>
                <errorMessage />
                <errorMessage>Invalid record link</errorMessage>
            </errorMessages>
        </validationResult></data></record>""",
    )

    with pytest.raises(CoraValidationError) as error:
        cora_client.validate_record(data_group, record_type="someRecordType")

    assert error.value.errors == ["Title is required", "Invalid record link"]
    assert "Title is required" in str(error.value)
    assert "Invalid record link" in str(error.value)


def test_validate_record_raises_validation_error_without_messages(
    requests_mock, cora_client
):
    data_group = ET.fromstring("<someGroup />")
    requests_mock.post(
        f"{cora_client.rest_url}/record/workOrder",
        text="<record><valid>false</valid></record>",
    )

    with pytest.raises(CoraValidationError) as error:
        cora_client.validate_record(data_group, record_type="someRecordType")

    assert error.value.errors == []
    assert str(error.value) == "CoraValidationError: Data group failed validation"


def test_validate_record_serializes_unicode_as_utf8(requests_mock, cora_client):
    data_group = ET.fromstring(
        "<someGroup><title>\u00c5ngstr\u00f6m</title></someGroup>"
    )
    requests_mock.post(
        f"{cora_client.rest_url}/record/workOrder",
        text="<record><valid>true</valid></record>",
    )

    cora_client.validate_record(data_group, record_type="someRecordType")

    body = requests_mock.last_request.body
    assert body.startswith(b'<?xml version="1.0" encoding="UTF-8"?>\n')
    assert "\u00c5ngstr\u00f6m".encode("utf-8") in body
    assert requests_mock.last_request.headers["Content-Length"] == str(len(body))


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
def test_validate_record_raises_http_error(
    requests_mock, cora_client, status_code, error_type
):
    data_group = ET.fromstring("<someGroup />")
    requests_mock.post(
        f"{cora_client.rest_url}/record/workOrder",
        status_code=status_code,
        text="Some error message",
    )

    with pytest.raises(error_type) as error:
        cora_client.validate_record(data_group, record_type="someRecordType")

    assert error.value.code == status_code
    assert error.value.message == "Some error message"


@pytest.mark.parametrize(
    "request_error_type",
    [requests.ConnectionError, requests.ConnectTimeout, requests.ReadTimeout],
)
def test_validate_record_raises_transport_error(
    requests_mock, cora_client, request_error_type
):
    data_group = ET.fromstring("<someGroup />")
    request_error = request_error_type("Request failed")
    requests_mock.post(f"{cora_client.rest_url}/record/workOrder", exc=request_error)

    with pytest.raises(CoraTransportError) as error:
        cora_client.validate_record(data_group, record_type="someRecordType")

    assert error.value.__cause__ is request_error


def test_validate_record_rejects_response_without_validation_result(
    requests_mock, cora_client
):
    data_group = ET.fromstring("<someGroup />")
    requests_mock.post(f"{cora_client.rest_url}/record/workOrder", text="<record />")

    with pytest.raises(ValueError, match="Validation result not found in response"):
        cora_client.validate_record(data_group, record_type="someRecordType")


def test_validate_record_raises_http_error_with_empty_body(requests_mock, cora_client):
    data_group = ET.fromstring("<someGroup />")
    requests_mock.post(
        f"{cora_client.rest_url}/record/workOrder", status_code=500, text=""
    )

    with pytest.raises(CoraHTTPError) as error:
        cora_client.validate_record(data_group, record_type="someRecordType")

    assert error.value.code == 500
    assert error.value.message == ""
