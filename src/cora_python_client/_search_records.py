import requests
from xml.etree import ElementTree as ET
from xml.etree.ElementTree import Element

from cora_python_client.errors import (
    AuthenticationError,
    AuthorizationError,
    ConflictError,
    CoraHTTPError,
    NotFoundError,
    TransportError,
)
from cora_python_client.record import Record
from cora_python_client.record_list import RecordList

error_types = {
    401: AuthenticationError,
    403: AuthorizationError,
    404: NotFoundError,
    409: ConflictError,
}


def search_records(
    base_url: str,
    search_id: str,
    search_data: Element,
    auth_token: str | None = None,
) -> RecordList[Record]:
    headers = {"Accept": "application/vnd.cora.recordList+xml"}
    if auth_token is not None:
        headers["authToken"] = auth_token

    try:
        response = requests.get(
            f"{base_url}/searchResult/{search_id}",
            headers=headers,
            params={"searchData": ET.tostring(search_data, encoding="unicode")},
        )
    except requests.RequestException as error:
        raise TransportError(str(error)) from error

    if response.status_code != 200:
        error_type = error_types.get(response.status_code, CoraHTTPError)
        raise error_type(code=response.status_code, message=response.text)

    result_xml = ET.fromstring(response.text)
    return RecordList(
        from_no=int(result_xml.findtext("./fromNo", "")),
        to_no=int(result_xml.findtext("./toNo", "")),
        total_no=int(result_xml.findtext("./totalNo", "")),
        records=[Record(record) for record in result_xml.findall("./data/record")],
    )
