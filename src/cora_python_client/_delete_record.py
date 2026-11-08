import requests
from cora_python_client import CoraRecord
from cora_python_client.errors import (
    CoraAuthenticationError,
    CoraAuthorizationError,
    CoraConflictError,
    CoraHTTPError,
    CoraNotFoundError,
    CoraTransportError,
)

error_types = {
    401: CoraAuthenticationError,
    403: CoraAuthorizationError,
    404: CoraNotFoundError,
    409: CoraConflictError,
}


def delete_record(record: CoraRecord, auth_token: str | None = None) -> None:
    request_url = record.delete_url
    if not request_url:
        raise ValueError("Delete URL not found in action link")

    headers = {"Accept": "text/plain"}
    if auth_token is not None:
        headers["authToken"] = auth_token

    try:
        response = requests.delete(request_url, headers=headers)
    except requests.RequestException as error:
        raise CoraTransportError(str(error)) from error

    if response.status_code != 200:
        error_type = error_types.get(response.status_code, CoraHTTPError)
        raise error_type(code=response.status_code, message=response.text)
