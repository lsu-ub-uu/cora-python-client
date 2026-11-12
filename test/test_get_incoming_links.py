import xml.etree.ElementTree as ET

import pytest
import requests

from cora_python_client import (
    CoraAuthenticationError,
    CoraAuthorizationError,
    CoraConflictError,
    CoraHTTPError,
    CoraNotFoundError,
    CoraRecord,
    CoraRecordList,
    CoraRecordToRecordLink,
    CoraTransportError,
)

incoming_links_url = "http://test.com/record/someType/someId/incomingLinks"
record_xml = f"""<record>
    <data><someGroup><recordInfo><id>someId</id></recordInfo></someGroup></data>
    <actionLinks><read_incoming_links><url>{incoming_links_url}</url></read_incoming_links></actionLinks>
</record>"""
response_xml = """<recordList>
    <fromNo>0</fromNo>
    <toNo>2</toNo>
    <totalNo>5</totalNo>
    <data>
    <recordToRecordLink>
        <from>
            <linkedRecordType>validationType</linkedRecordType>
            <linkedRecordId>first</linkedRecordId>
            <actionLinks><read><url>https://cora.example.org/first</url></read></actionLinks>
        </from>
        <to>
            <linkedRecordType>recordType</linkedRecordType>
            <linkedRecordId>someRecordType</linkedRecordId>
        </to>
    </recordToRecordLink>
    <recordToRecordLink>
        <from>
            <linkedRecordType>validationType</linkedRecordType>
            <linkedRecordId>second</linkedRecordId>
        </from>
        <to>
            <linkedRecordType>recordType</linkedRecordType>
            <linkedRecordId>someRecordType</linkedRecordId>
        </to>
    </recordToRecordLink>
</data>
</recordList>"""


def test_get_incoming_links_without_auth_returns_record_list(
    requests_mock, cora_client
):
    requests_mock.get(
        incoming_links_url,
        text=response_xml,
        request_headers={"Accept": "application/vnd.cora.recordList+xml"},
    )

    links = cora_client.get_incoming_links(CoraRecord(ET.fromstring(record_xml)))

    assert isinstance(links, CoraRecordList)
    assert links.from_no == 0
    assert links.to_no == 2
    assert links.total_no == 5
    assert all(isinstance(link, CoraRecordToRecordLink) for link in links.records)
    assert [link.from_record_id for link in links.records] == ["first", "second"]
    assert [link.from_record_type for link in links.records] == [
        "validationType",
        "validationType",
    ]
    assert [link.to_record_id for link in links.records] == [
        "someRecordType",
        "someRecordType",
    ]
    assert links.records[0].from_read_url == "https://cora.example.org/first"
    assert "authToken" not in requests_mock.last_request.headers


def test_get_incoming_links_with_auth_returns_record_list(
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
        CoraRecord(ET.fromstring(record_xml))
    )

    assert isinstance(links, CoraRecordList)
    assert [link.from_record_id for link in links.records] == ["first", "second"]


def test_get_incoming_links_returns_empty_list(requests_mock, cora_client):
    requests_mock.get(
        incoming_links_url,
        text="""<recordList>
            <fromNo>0</fromNo>
            <toNo>0</toNo>
            <totalNo>0</totalNo>
            <data />
        </recordList>""",
    )

    result = cora_client.get_incoming_links(CoraRecord(ET.fromstring(record_xml)))

    assert isinstance(result, CoraRecordList)
    assert result.from_no == 0
    assert result.to_no == 0
    assert result.total_no == 0
    assert result.records == []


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
def test_get_incoming_links_raises_http_error(
    requests_mock, cora_client, status_code, error_type
):
    requests_mock.get(
        incoming_links_url, status_code=status_code, text="Some error message"
    )

    with pytest.raises(error_type) as error:
        cora_client.get_incoming_links(CoraRecord(ET.fromstring(record_xml)))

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

    with pytest.raises(CoraTransportError) as error:
        cora_client.get_incoming_links(CoraRecord(ET.fromstring(record_xml)))

    assert error.value.__cause__ is request_error


def test_get_incoming_links_requires_action_link(cora_client):
    record = CoraRecord(ET.fromstring("<record />"))

    with pytest.raises(ValueError, match="Incoming links URL not found"):
        cora_client.get_incoming_links(record)
