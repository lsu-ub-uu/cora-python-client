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
    CoraRecordList,
    CoraTransportError,
)

error_types = {
    401: CoraAuthenticationError,
    403: CoraAuthorizationError,
    404: CoraNotFoundError,
    409: CoraConflictError,
}


def search_records(
    base_url: str,
    search_id: str,
    search_data: Element,
    auth_token: str | None = None,
) -> CoraRecordList[CoraRecord]:
    headers = {"Accept": "application/vnd.cora.recordList+xml"}
    if auth_token is not None:
        headers["authToken"] = auth_token

    try:
        response = requests.get(
            f"{base_url}/record/searchResult/{search_id}",
            headers=headers,
            params={"searchData": serialize_xml(search_data)},
        )
    except requests.RequestException as error:
        raise CoraTransportError(str(error)) from error

    if response.status_code != 200:
        error_type = error_types.get(response.status_code, CoraHTTPError)
        raise error_type(code=response.status_code, message=response.text)

    result_xml = ET.fromstring(response.text)
    return CoraRecordList(
        from_no=int(result_xml.findtext("./fromNo", "")),
        to_no=int(result_xml.findtext("./toNo", "")),
        total_no=int(result_xml.findtext("./totalNo", "")),
        records=[CoraRecord(record) for record in result_xml.findall("./data/record")],
    )
