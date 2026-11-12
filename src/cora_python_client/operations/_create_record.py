import requests
from ._serialize_xml import serialize_xml
from xml.etree import ElementTree as ET
from xml.etree.ElementTree import Element
from cora_python_client import (
    CoraAuthenticationError,
    CoraAuthorizationError,
    CoraConflictError,
    CoraHTTPError,
    CoraNotFoundError,
    CoraRecord,
    CoraTransportError,
)

error_types = {
    401: CoraAuthenticationError,
    403: CoraAuthorizationError,
    404: CoraNotFoundError,
    409: CoraConflictError,
}


def create_record(
    base_url: str, data_group: Element, record_type: str, auth_token: str | None = None
) -> CoraRecord:
    headers = {
        "Content-Type": "application/vnd.cora.recordgroup+xml",
        "Accept": "application/vnd.cora.record+xml",
    }
    if auth_token is not None:
        headers["authToken"] = auth_token

    request_body = serialize_xml(data_group)
    try:
        response = requests.post(
            f"{base_url}/record/{record_type}", headers=headers, data=request_body
        )
    except requests.RequestException as error:
        raise CoraTransportError(str(error)) from error

    if response.status_code != 201:
        error_type = error_types.get(response.status_code, CoraHTTPError)
        raise error_type(code=response.status_code, message=response.text)

    return CoraRecord(ET.fromstring(response.text))
