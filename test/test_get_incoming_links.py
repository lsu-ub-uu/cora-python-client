import xml.etree.ElementTree as ET

import pytest
import requests

from cora_python_client import (
    AuthenticationError,
    AuthorizationError,
    ConflictError,
    CoraHTTPError,
    NotFoundError,
    Record,
    TransportError,
)

incoming_links_url = "http://test.com/record/someType/someId/incomingLinks"
record_xml = f"""<record>
    <data><someGroup><recordInfo><id>someId</id></recordInfo></someGroup></data>
    <actionLinks><incomingLinks><url>{incoming_links_url}</url></incomingLinks></actionLinks>
</record>"""
response_xml = """<recordList><data>
    <recordToRecordLink><from><linkedRecordId>first</linkedRecordId></from></recordToRecordLink>
    <recordToRecordLink><from><linkedRecordId>second</linkedRecordId></from></recordToRecordLink>
</data></recordList>"""


def test_get_incoming_links_without_auth_returns_link_elements(
    requests_mock, cora_client
):
    requests_mock.get(
        incoming_links_url,
        text=response_xml,
        request_headers={"Accept": "application/vnd.cora.recordList+xml"},
    )

    links = cora_client.get_incoming_links(Record(ET.fromstring(record_xml)))

    assert [link.findtext("./from/linkedRecordId") for link in links] == [
        "first",
        "second",
    ]
    assert "authToken" not in requests_mock.last_request.headers


def test_get_incoming_links_with_auth_returns_link_elements(
    requests_mock, cora_client_authenticated
):
    requests_mock.get(
        incoming_links_url,
        text=response_xml,
        request_headers={
            "Accept": "application/vnd.cora.recordList+xml",
            "authToken": cora_client_authenticated.auth_token,
        },
    )

    links = cora_client_authenticated.get_incoming_links(
        Record(ET.fromstring(record_xml))
    )

    assert [link.findtext("./from/linkedRecordId") for link in links] == [
        "first",
        "second",
    ]


def test_get_incoming_links_returns_empty_list(requests_mock, cora_client):
    requests_mock.get(incoming_links_url, text="<recordList><data /></recordList>")

    assert cora_client.get_incoming_links(Record(ET.fromstring(record_xml))) == []


@pytest.mark.parametrize(
    ("status_code", "error_type"),
    [
        (400, CoraHTTPError),
        (401, AuthenticationError),
        (403, AuthorizationError),
        (404, NotFoundError),
        (409, ConflictError),
        (500, CoraHTTPError),
    ],
)
def test_get_incoming_links_raises_http_error(
    requests_mock, cora_client, status_code, error_type
):
    requests_mock.get(
        incoming_links_url, status_code=status_code, text="Some error message"
    )

    with pytest.raises(error_type) as error:
        cora_client.get_incoming_links(Record(ET.fromstring(record_xml)))

    assert error.value.code == status_code
    assert error.value.message == "Some error message"


@pytest.mark.parametrize(
    "request_error_type",
    [requests.ConnectionError, requests.ConnectTimeout, requests.ReadTimeout],
)
def test_get_incoming_links_raises_transport_error(
    requests_mock, cora_client, request_error_type
):
    request_error = request_error_type("Request failed")
    requests_mock.get(incoming_links_url, exc=request_error)

    with pytest.raises(TransportError) as error:
        cora_client.get_incoming_links(Record(ET.fromstring(record_xml)))

    assert error.value.__cause__ is request_error


def test_get_incoming_links_requires_action_link(cora_client):
    record = Record(ET.fromstring("<record />"))

    with pytest.raises(ValueError, match="Incoming links URL not found"):
        cora_client.get_incoming_links(record)
