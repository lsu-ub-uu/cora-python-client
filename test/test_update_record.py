from xml.etree import ElementTree as ET

import pytest
import requests

from cora_python_client import (
    CoraAuthenticationError,
    CoraAuthorizationError,
    CoraConflictError,
    CoraHTTPError,
    CoraNotFoundError,
    CoraRecord,
    CoraTransportError,
)
from test.test_helper import assert_equal_for_xml_and_xml_string

update_url = "https://update.example.org/record/someRecordType/someRecordId"
content_type = "application/vnd.example.recordgroup+xml"
accept = "application/vnd.example.record+xml"
response_xml = """<record>
    <data><someGroup><recordInfo>
        <id>someRecordId</id>
        <type><linkedRecordType>recordType</linkedRecordType>
            <linkedRecordId>someRecordType</linkedRecordId></type>
    </recordInfo><title>Server title</title></someGroup></data>
    <actionLinks><read><url>https://example.org/updated</url></read></actionLinks>
</record>"""


@pytest.fixture
def record_to_update():
    return CoraRecord(ET.fromstring(f"""<record>
        <data><someGroup><title>Original title</title></someGroup></data>
        <actionLinks><update>
            <url>{update_url}</url>
            <contentType>{content_type}</contentType>
            <accept>{accept}</accept>
        </update></actionLinks>
    </record>"""))


def test_update_record_successfully_without_auth(
    requests_mock, cora_client, record_to_update
):
    requests_mock.post(
        update_url,
        status_code=200,
        text=response_xml,
        request_headers={"Content-Type": content_type, "Accept": accept},
    )
    title = record_to_update.xml.find("./data/someGroup/title")
    assert title is not None
    title.text = "Changed title"

    updated_record = cora_client.update_record(record_to_update)

    assert updated_record is not record_to_update
    assert updated_record.id == "someRecordId"
    assert updated_record.type == "someRecordType"
    assert_equal_for_xml_and_xml_string(updated_record.xml, response_xml)
    body = requests_mock.last_request.body
    assert body.startswith(b"<?xml")
    assert_equal_for_xml_and_xml_string(
        ET.fromstring(body), "<someGroup><title>Changed title</title></someGroup>"
    )
    assert title.text == "Changed title"
    assert "authToken" not in requests_mock.last_request.headers


def test_update_record_successfully_with_auth(
    requests_mock, cora_client_authenticated, record_to_update
):
    requests_mock.post(
        update_url,
        status_code=200,
        text=response_xml,
        request_headers={
            "Content-Type": content_type,
            "Accept": accept,
            "authToken": cora_client_authenticated.auth_token,
        },
    )
    title = record_to_update.xml.find("./data/someGroup/title")
    assert title is not None
    title.text = "Changed title"

    updated_record = cora_client_authenticated.update_record(record_to_update)

    assert updated_record is not record_to_update
    assert updated_record.id == "someRecordId"
    assert updated_record.type == "someRecordType"
    assert_equal_for_xml_and_xml_string(updated_record.xml, response_xml)
    body = requests_mock.last_request.body
    assert body.startswith(b"<?xml")
    assert_equal_for_xml_and_xml_string(
        ET.fromstring(body), "<someGroup><title>Changed title</title></someGroup>"
    )
    assert title.text == "Changed title"
    assert requests_mock.last_request.headers["authToken"] == (
        cora_client_authenticated.auth_token
    )


def test_update_record_serializes_unicode_as_utf8(
    requests_mock, cora_client, record_to_update
):
    title = record_to_update.xml.find("./data/someGroup/title")
    assert title is not None
    title.text = "\u00c5ngstr\u00f6m"
    requests_mock.post(update_url, status_code=200, text=response_xml)

    cora_client.update_record(record_to_update)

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
def test_update_record_raises_http_error(
    requests_mock, cora_client, record_to_update, status_code, error_type
):
    requests_mock.post(update_url, status_code=status_code, text="Some error message")

    with pytest.raises(error_type) as error:
        cora_client.update_record(record_to_update)

    assert error.value.code == status_code
    assert error.value.message == "Some error message"
    assert requests_mock.call_count == 2


def test_update_record_raises_http_error_with_empty_body(
    requests_mock, cora_client, record_to_update
):
    requests_mock.post(update_url, status_code=500, text="")

    with pytest.raises(CoraHTTPError) as error:
        cora_client.update_record(record_to_update)

    assert error.value.code == 500
    assert error.value.message == ""


@pytest.mark.parametrize(
    "request_error_type",
    [requests.ConnectionError, requests.ConnectTimeout, requests.ReadTimeout],
)
def test_update_record_raises_transport_error(
    requests_mock, cora_client, record_to_update, request_error_type
):
    request_error = request_error_type("Request failed")
    requests_mock.post(update_url, exc=request_error)

    with pytest.raises(CoraTransportError) as error:
        cora_client.update_record(record_to_update)

    assert error.value.__cause__ is request_error
    assert requests_mock.call_count == 2


@pytest.mark.parametrize(
    ("path", "message"),
    [
        ("./actionLinks/update", "Update URL not found in action link"),
        ("./actionLinks/update/url", "Update URL not found in action link"),
        (
            "./actionLinks/update/contentType",
            "Content-Type not found in update action link",
        ),
        ("./actionLinks/update/accept", "Accept not found in update action link"),
        ("./data", "Data group not found in record"),
        ("./data/someGroup", "Data group not found in record"),
    ],
)
def test_update_record_rejects_missing_required_data(
    requests_mock, cora_client, record_to_update, path, message
):
    parent_path, _, child_name = path.rpartition("/")
    parent = record_to_update.xml.find(parent_path)
    assert parent is not None
    child = parent.find(child_name)
    assert child is not None
    parent.remove(child)

    with pytest.raises(ValueError, match=message):
        cora_client.update_record(record_to_update)

    assert requests_mock.call_count == 1
    assert requests_mock.last_request.url == f"{cora_client.base_url}/rest/"


@pytest.mark.parametrize(
    ("name", "message"),
    [
        ("url", "Update URL not found in action link"),
        ("contentType", "Content-Type not found in update action link"),
        ("accept", "Accept not found in update action link"),
    ],
)
def test_update_record_rejects_empty_action_link_values(
    requests_mock, cora_client, record_to_update, name, message
):
    element = record_to_update.xml.find(f"./actionLinks/update/{name}")
    assert element is not None
    element.text = None

    with pytest.raises(ValueError, match=message):
        cora_client.update_record(record_to_update)

    assert requests_mock.call_count == 1
    assert requests_mock.last_request.url == f"{cora_client.base_url}/rest/"
