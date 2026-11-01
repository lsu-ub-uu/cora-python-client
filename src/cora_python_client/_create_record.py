import requests
from xml.etree import ElementTree as ET
from xml.etree.ElementTree import Element
from cora_python_client.record import Record
from cora_python_client.errors import (
    AuthenticationError,
    AuthorizationError,
    ConflictError,
    CoraHTTPError,
    NotFoundError,
    TransportError,
)

error_types = {
    401: AuthenticationError,
    403: AuthorizationError,
    404: NotFoundError,
    409: ConflictError,
}


def create_record(
    base_url: str, data_group: Element, record_type: str, auth_token: str | None = None
) -> Record:
    headers = {
        "Content-Type": "application/vnd.cora.recordgroup+xml",
        "Accept": "application/vnd.cora.record+xml",
    }
    if auth_token is not None:
        headers["authToken"] = auth_token

    request_body = ET.tostring(data_group, encoding="utf-8", xml_declaration=True)
    try:
        response = requests.post(
            f"{base_url}/record/{record_type}", headers=headers, data=request_body
        )
    except requests.RequestException as error:
        raise TransportError(str(error)) from error

    if response.status_code != 201:
        error_type = error_types.get(response.status_code, CoraHTTPError)
        raise error_type(code=response.status_code, message=response.text)

    return Record(ET.fromstring(response.text))
