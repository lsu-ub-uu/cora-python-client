import pytest
import requests

from cora_python_client import (
    AuthenticationError,
    AuthorizationError,
    ConflictError,
    CoraHTTPError,
    NotFoundError,
    TransportError,
)
from test.test_helper import assert_equal_for_xml_and_xml_string

mock_response_data = """<?xml version="1.0" encoding="UTF-8" ?>
<recordList>
    <data>
        <record>
            <data>
                <someGroup>
                    <recordInfo>
                        <id>someRecordId</id>
                        <type>
                            <linkedRecordType>recordType</linkedRecordType>
                            <linkedRecordId>someRecordType</linkedRecordId>
                        </type>
                    </recordInfo>
                </someGroup>
            </data>
            <actionLinks>
                <read><url>http://test.com/record/someRecordType/someRecordId</url></read>
            </actionLinks>
        </record>
        <record>
            <data>
                <someGroup>
                    <recordInfo>
                        <id>anotherRecordId</id>
                        <type>
                            <linkedRecordType>recordType</linkedRecordType>
                            <linkedRecordId>someRecordType</linkedRecordId>
                        </type>
                    </recordInfo>
                </someGroup>
            </data>
        </record>
    </data>
</recordList>"""


def test_list_records_returns_records_successfully_without_auth(
    requests_mock, cora_client
):
    requests_mock.get(
        f"{cora_client.base_url}/record/someRecordType",
        text=mock_response_data,
        request_headers={"Accept": "application/vnd.cora.recordList+xml"},
    )

    records = cora_client.list_records(record_type="someRecordType")

    assert [record.id for record in records] == ["someRecordId", "anotherRecordId"]
    assert [record.type for record in records] == ["someRecordType", "someRecordType"]
    assert "authToken" not in requests_mock.last_request.headers
    assert_equal_for_xml_and_xml_string(
        records[0].xml,
        """<record>
            <data>
                <someGroup>
                    <recordInfo>
                        <id>someRecordId</id>
                        <type>
                            <linkedRecordType>recordType</linkedRecordType>
                            <linkedRecordId>someRecordType</linkedRecordId>
                        </type>
                    </recordInfo>
                </someGroup>
            </data>
            <actionLinks>
                <read><url>http://test.com/record/someRecordType/someRecordId</url></read>
            </actionLinks>
        </record>""",
    )


def test_list_records_returns_records_successfully_with_auth(
    requests_mock, cora_client_authenticated
):
    requests_mock.get(
        f"{cora_client_authenticated.base_url}/record/someRecordType",
        text=mock_response_data,
        request_headers={
            "Accept": "application/vnd.cora.recordList+xml",
            "authToken": cora_client_authenticated.auth_token,
        },
    )

    records = cora_client_authenticated.list_records(record_type="someRecordType")

    assert [record.id for record in records] == ["someRecordId", "anotherRecordId"]
    assert [record.type for record in records] == ["someRecordType", "someRecordType"]


def test_list_records_returns_empty_list(requests_mock, cora_client):
    requests_mock.get(
        f"{cora_client.base_url}/record/someRecordType",
        text="<recordList><data /></recordList>",
    )

    assert cora_client.list_records(record_type="someRecordType") == []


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
def test_list_records_raises_error_for_unsuccessful_http_status(
    requests_mock, status_code, error_type, cora_client
):
    requests_mock.get(
        f"{cora_client.base_url}/record/someRecordType",
        status_code=status_code,
        text="Some error message",
    )

    with pytest.raises(error_type) as error:
        cora_client.list_records(record_type="someRecordType")

    assert error.value.code == status_code
    assert error.value.message == "Some error message"


def test_list_records_raises_http_error_with_empty_response_body(
    requests_mock, cora_client
):
    requests_mock.get(
        f"{cora_client.base_url}/record/someRecordType",
        status_code=500,
        text="",
    )

    with pytest.raises(CoraHTTPError) as error:
        cora_client.list_records(record_type="someRecordType")

    assert error.value.code == 500
    assert error.value.message == ""


@pytest.mark.parametrize(
    "request_error_type",
    [requests.ConnectionError, requests.ConnectTimeout, requests.ReadTimeout],
)
def test_list_records_raises_transport_error_for_request_failure(
    requests_mock, request_error_type, cora_client
):
    request_error = request_error_type("Request failed")
    requests_mock.get(
        f"{cora_client.base_url}/record/someRecordType",
        exc=request_error,
    )

    with pytest.raises(TransportError) as error:
        cora_client.list_records(record_type="someRecordType")

    assert error.value.__cause__ is request_error
