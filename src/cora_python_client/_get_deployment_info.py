from typing import Any

import requests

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


def get_deployment_info(base_url: str) -> dict[str, Any]:
    headers = {"Accept": "application/vnd.cora.deploymentInfo+json"}
    try:
        response = requests.get(f"{base_url.rstrip('/')}/rest/", headers=headers)
    except requests.RequestException as error:
        raise TransportError(str(error)) from error

    if response.status_code != 200:
        error_type = error_types.get(response.status_code, CoraHTTPError)
        raise error_type(code=response.status_code, message=response.text)

    return response.json()
