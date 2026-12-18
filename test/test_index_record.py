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


index_url = "https://index.example.org/rest/record/workOrder"
content_type = "application/vnd.cora.recordgroup+xml"
accept = "application/vnd.cora.record+xml"
response_xml = """<record>
    <data><example><recordInfo>
        <id>example:123</id>
        <type><linkedRecordId>example</linkedRecordId></type>
    </recordInfo></example></data>
</record>"""


@pytest.fixture
def record_to_index():
    return CoraRecord(f"""
        <record>
            <data><example><recordInfo>
                <id>example:123</id>
                <type><linkedRecordId>example</linkedRecordId></type>
            </recordInfo></example></data>
            <actionLinks>
                <index>
                    <requestMethod>POST</requestMethod>
                    <rel>index</rel>
                    <url>{index_url}</url>
                    <contentType>{content_type}</contentType>
                    <accept>{accept}</accept>
                    <body>
                        <workOrder>
                            <recordType>
                                <linkedRecordType>recordType</linkedRecordType>
                                <linkedRecordId>example</linkedRecordId>
                                <recordId>example:123</recordId>
                                <type>index</type>
                            </recordType>
                        </workOrder>
                    </body>
                </index>
            </actionLinks>
        </record>
    """)


def test_index_record_uses_action_link_without_auth(
    requests_mock, cora_client, record_to_index
):
    requests_mock.post(
        index_url,
        status_code=201,
        text=response_xml,
        request_headers={"Content-Type": content_type, "Accept": accept},
    )

    indexed = cora_client.index_record(record_to_index)

    assert indexed.id == "example:123"
    assert_equal_for_xml_and_xml_string(indexed.xml, response_xml)
    assert requests_mock.last_request.method == "POST"
    assert_equal_for_xml_and_xml_string(
        ET.fromstring(requests_mock.last_request.body),
        """
        <workOrder>
            <type>index</type>
            <recordId>example:123</recordId>
            <recordType>
                <linkedRecordType>recordType</linkedRecordType>
                <linkedRecordId>example</linkedRecordId>
            </recordType>
        </workOrder>
        """,
    )
    assert "authToken" not in requests_mock.last_request.headers


def test_index_record_uses_auth_token(
    requests_mock, cora_client_authenticated, record_to_index
):
    requests_mock.post(
        index_url,
        status_code=201,
        text=response_xml,
        request_headers={
            "Content-Type": content_type,
            "Accept": accept,
            "authToken": cora_client_authenticated.auth_token,
        },
    )

    cora_client_authenticated.index_record(record_to_index)

    assert (
        requests_mock.last_request.headers["authToken"]
        == cora_client_authenticated.auth_token
    )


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
def test_index_record_raises_http_error(
    requests_mock, cora_client, record_to_index, status_code, error_type
):
    requests_mock.post(index_url, status_code=status_code, text="Index failed")

    with pytest.raises(error_type) as error:
        cora_client.index_record(record_to_index)

    assert error.value.code == status_code
    assert error.value.message == "Index failed"


def test_index_record_rejects_200_response(
    requests_mock, cora_client, record_to_index
):
    requests_mock.post(index_url, status_code=200, text=response_xml)

    with pytest.raises(CoraHTTPError) as error:
        cora_client.index_record(record_to_index)

    assert error.value.code == 200


def test_index_record_raises_transport_error(
    requests_mock, cora_client, record_to_index
):
    request_error = requests.ConnectionError("Request failed")
    requests_mock.post(index_url, exc=request_error)

    with pytest.raises(CoraTransportError) as error:
        cora_client.index_record(record_to_index)

    assert error.value.__cause__ is request_error


def test_index_record_ignores_action_link_body(requests_mock, cora_client, record_to_index):
    body = record_to_index.xml.find("./actionLinks/index/body/workOrder")
    assert body is not None
    record_id = body.find("./recordType/recordId")
    assert record_id is not None
    record_id.text = "wrong:record"
    requests_mock.post(index_url, status_code=201, text=response_xml)

    cora_client.index_record(record_to_index)

    request_body = ET.fromstring(requests_mock.last_request.body)
    assert request_body.findtext("./recordId") == "example:123"
    assert request_body.findtext("./recordType/linkedRecordId") == "example"


def test_index_record_serializes_record_values_safely(
    requests_mock, cora_client, record_to_index
):
    record_to_index.xml.find("./data/example/recordInfo/id").text = "example:a&b"
    record_to_index.xml.find(
        "./data/example/recordInfo/type/linkedRecordId"
    ).text = "type<&"
    requests_mock.post(index_url, status_code=201, text=response_xml)

    cora_client.index_record(record_to_index)

    request_body = ET.fromstring(requests_mock.last_request.body)
    assert request_body.findtext("./recordId") == "example:a&b"
    assert request_body.findtext("./recordType/linkedRecordId") == "type<&"


@pytest.mark.parametrize(
    ("path", "message"),
    [
        ("url", "Index URL not found in action link"),
        ("requestMethod", "Request method not found in index action link"),
        ("contentType", "Content-Type not found in index action link"),
        ("accept", "Accept not found in index action link"),
    ],
)
def test_index_record_rejects_incomplete_action_link(
    requests_mock, cora_client, record_to_index, path, message
):
    action = record_to_index.xml.find("./actionLinks/index")
    assert action is not None
    element = action.find(path)
    assert element is not None
    action.remove(element)

    with pytest.raises(ValueError, match=message):
        cora_client.index_record(record_to_index)

    assert requests_mock.call_count == 1
