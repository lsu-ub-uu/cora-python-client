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


def test_get_record_returns_record_successfully_without_auth(
    requests_mock, cora_client
):
    mock_response_data = """<?xml version="1.0" encoding="UTF-8" ?>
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
    </record>"""

    requests_mock.get(
        f"{cora_client.rest_url}/record/someRecordType/someRecordId",
        text=mock_response_data,
        request_headers={"Accept": "application/vnd.cora.record+xml"},
    )

    record = cora_client.get_record(
        record_type="someRecordType", record_id="someRecordId"
    )

    assert record.id == "someRecordId"
    assert record.type == "someRecordType"
    assert_equal_for_xml_and_xml_string(
        record.xml,
        """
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
                </record>
            """,
    )


def test_get_record_returns_record_successfully_with_auth(
    requests_mock, cora_client_authenticated
):
    mock_response_data = """<?xml version="1.0" encoding="UTF-8" ?>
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
    </record>"""

    requests_mock.get(
        f"{cora_client_authenticated.rest_url}/record/someRecordType/someRecordId",
        text=mock_response_data,
        request_headers={
            "Accept": "application/vnd.cora.record+xml",
            "authToken": cora_client_authenticated.auth_token,
        },
    )

    record = cora_client_authenticated.get_record(
        record_type="someRecordType", record_id="someRecordId"
    )

    assert record.id == "someRecordId"
    assert record.type == "someRecordType"
    assert_equal_for_xml_and_xml_string(
        record.xml,
        """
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
                </record>
            """,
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
def test_raises_error_for_unsuccessful_http_status(
    requests_mock, status_code, error_type, cora_client
):
    requests_mock.get(
        f"{cora_client.rest_url}/record/someRecordType/someRecordId",
        status_code=status_code,
        text="Some error message",
    )
    with pytest.raises(error_type) as error:
        cora_client.get_record(record_type="someRecordType", record_id="someRecordId")

    assert error.value.code == status_code
    assert error.value.message == "Some error message"


def test_raises_http_error_with_empty_response_body(requests_mock, cora_client):
    requests_mock.get(
        f"{cora_client.rest_url}/record/someRecordType/someRecordId",
        status_code=500,
        text="",
    )
    with pytest.raises(CoraHTTPError) as error:
        cora_client.get_record(record_type="someRecordType", record_id="someRecordId")

    assert error.value.code == 500
    assert error.value.message == ""


@pytest.mark.parametrize(
    "request_error_type",
    [requests.ConnectionError, requests.ConnectTimeout, requests.ReadTimeout],
)
def test_raises_transport_error_for_request_failure(
    requests_mock, request_error_type, cora_client
):
    request_error = request_error_type("Request failed")
    requests_mock.get(
        f"{cora_client.rest_url}/record/someRecordType/someRecordId",
        exc=request_error,
    )
    with pytest.raises(CoraTransportError) as error:
        cora_client.get_record(record_type="someRecordType", record_id="someRecordId")

    assert error.value.__cause__ is request_error
