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
)
from test.test_helper import assert_equal_for_xml_and_xml_string

response_xml = """<record>
    <data><someGroup><recordInfo>
        <id>someRecordId</id>
        <type><linkedRecordType>recordType</linkedRecordType>
            <linkedRecordId>someRecordType</linkedRecordId></type>
    </recordInfo><title>Created title</title></someGroup></data>
    <actionLinks><read><url>https://example.org/created</url></read></actionLinks>
</record>"""


def test_create_record_successfully_without_auth(requests_mock, cora_client):
    data_group = ET.fromstring("<someGroup><title>Created title</title></someGroup>")
    requests_mock.post(
        f"{cora_client.rest_url}/record/someRecordType",
        status_code=201,
        text=response_xml,
        request_headers={
            "Content-Type": "application/vnd.cora.recordgroup+xml",
            "Accept": "application/vnd.cora.record+xml",
        },
    )

    record = cora_client.create_record(data_group, record_type="someRecordType")

    assert record.id == "someRecordId"
    assert record.type == "someRecordType"
    assert_equal_for_xml_and_xml_string(record.xml, response_xml)
    body = requests_mock.last_request.body
    assert body.startswith(b"<?xml")
    assert_equal_for_xml_and_xml_string(
        ET.fromstring(body), ET.tostring(data_group).decode()
    )
    assert "authToken" not in requests_mock.last_request.headers
    assert requests_mock.last_request.headers["Content-Length"] == str(len(body))


def test_create_record_successfully_with_auth(requests_mock, cora_client_authenticated):
    data_group = ET.fromstring("<someGroup><title>Created title</title></someGroup>")
    requests_mock.post(
        f"{cora_client_authenticated.rest_url}/record/someRecordType",
        status_code=201,
        text=response_xml,
        request_headers={
            "Content-Type": "application/vnd.cora.recordgroup+xml",
            "Accept": "application/vnd.cora.record+xml",
            "authToken": cora_client_authenticated.auth_token,
        },
    )

    record = cora_client_authenticated.create_record(
        data_group, record_type="someRecordType"
    )

    assert record.id == "someRecordId"
    assert record.type == "someRecordType"
    assert_equal_for_xml_and_xml_string(record.xml, response_xml)
    body = requests_mock.last_request.body
    assert body.startswith(b"<?xml")
    assert_equal_for_xml_and_xml_string(
        ET.fromstring(body), ET.tostring(data_group).decode()
    )
    assert requests_mock.last_request.headers["Content-Length"] == str(len(body))


def test_create_record_serializes_unicode_as_utf8(requests_mock, cora_client):
    data_group = ET.fromstring(
        "<someGroup><title>\u00c5ngstr\u00f6m</title></someGroup>"
    )
    requests_mock.post(
        f"{cora_client.rest_url}/record/someRecordType",
        status_code=201,
        text=response_xml,
    )

    cora_client.create_record(data_group, record_type="someRecordType")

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
def test_create_record_raises_http_error(
    requests_mock, cora_client, status_code, error_type
):
    data_group = ET.fromstring("<someGroup><title>Created title</title></someGroup>")
    requests_mock.post(
        f"{cora_client.rest_url}/record/someRecordType",
        status_code=status_code,
        text="Some error message",
    )

    with pytest.raises(error_type) as error:
        cora_client.create_record(data_group, record_type="someRecordType")

    assert error.value.code == status_code
    assert error.value.message == "Some error message"
    assert requests_mock.call_count == 2


def test_create_record_raises_http_error_with_empty_body(requests_mock, cora_client):
    data_group = ET.fromstring("<someGroup><title>Created title</title></someGroup>")
    requests_mock.post(
        f"{cora_client.rest_url}/record/someRecordType", status_code=500, text=""
    )

    with pytest.raises(CoraHTTPError) as error:
        cora_client.create_record(data_group, record_type="someRecordType")

    assert error.value.code == 500
    assert error.value.message == ""


@pytest.mark.parametrize(
    "request_error_type",
    [requests.ConnectionError, requests.ConnectTimeout, requests.ReadTimeout],
)
def test_create_record_raises_transport_error(
    requests_mock, cora_client, request_error_type
):
    data_group = ET.fromstring("<someGroup><title>Created title</title></someGroup>")
    request_error = request_error_type("Request failed")
    requests_mock.post(
        f"{cora_client.rest_url}/record/someRecordType", exc=request_error
    )

    with pytest.raises(CoraTransportError) as error:
        cora_client.create_record(data_group, record_type="someRecordType")

    assert error.value.__cause__ is request_error
    assert requests_mock.call_count == 2
