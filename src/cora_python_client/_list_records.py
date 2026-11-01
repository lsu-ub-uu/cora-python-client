import requests
from xml.etree import ElementTree as ET
from cora_python_client.record import Record
from cora_python_client.record_list import RecordList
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


def list_records(
    base_url: str, record_type: str, auth_token: str | None = None
) -> RecordList[Record]:
    headers = {"Accept": "application/vnd.cora.recordList+xml"}
    if auth_token is not None:
        headers["authToken"] = auth_token

    try:
        response = requests.get(f"{base_url}/record/{record_type}", headers=headers)
    except requests.RequestException as error:
        raise TransportError(str(error)) from error

    if response.status_code != 200:
        error_type = error_types.get(response.status_code, CoraHTTPError)
        raise error_type(code=response.status_code, message=response.text)

    record_list = ET.fromstring(response.text)
    return RecordList(
        from_no=int(record_list.findtext("./fromNo", "")),
        to_no=int(record_list.findtext("./toNo", "")),
        total_no=int(record_list.findtext("./totalNo", "")),
        records=[Record(record) for record in record_list.findall("./data/record")],
    )
