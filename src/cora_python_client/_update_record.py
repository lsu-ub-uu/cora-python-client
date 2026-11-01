import requests
from xml.etree import ElementTree as ET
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


def update_record(record: Record, auth_token: str | None = None) -> Record:
    request_url = record.update_url
    if not request_url:
        raise ValueError("Update URL not found in action link")

    content_type = record.xml.findtext("./actionLinks/update/contentType")
    if not content_type:
        raise ValueError("Content-Type not found in update action link")
    accept = record.xml.findtext("./actionLinks/update/accept")
    if not accept:
        raise ValueError("Accept not found in update action link")

    data_group = record.xml.find("./data/*")
    if data_group is None:
        raise ValueError("Data group not found in record")

    headers = {"Content-Type": content_type, "Accept": accept}
    if auth_token is not None:
        headers["authToken"] = auth_token

    request_body = ET.tostring(data_group, encoding="utf-8", xml_declaration=True)
    try:
        response = requests.post(request_url, headers=headers, data=request_body)
    except requests.RequestException as error:
        raise TransportError(str(error)) from error

    if response.status_code != 200:
        error_type = error_types.get(response.status_code, CoraHTTPError)
        raise error_type(code=response.status_code, message=response.text)

    return Record(ET.fromstring(response.text))
