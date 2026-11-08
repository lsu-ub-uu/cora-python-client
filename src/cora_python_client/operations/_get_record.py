import requests
from xml.etree import ElementTree as ET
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


def get_record(
    base_url: str, record_type: str, record_id: str, auth_token: str | None = None
) -> CoraRecord:
    headers = {"Accept": "application/vnd.cora.record+xml"}
    if auth_token is not None:
        headers["authToken"] = auth_token

    try:
        response = requests.get(
            f"{base_url}/record/{record_type}/{record_id}", headers=headers
        )
    except requests.RequestException as error:
        raise CoraTransportError(str(error)) from error

    if response.status_code != 200:
        error_type = error_types.get(response.status_code, CoraHTTPError)
        raise error_type(code=response.status_code, message=response.text)

    return CoraRecord(ET.fromstring(response.text))
