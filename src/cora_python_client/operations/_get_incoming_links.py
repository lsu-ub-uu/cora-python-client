import requests
from xml.etree import ElementTree as ET
from cora_python_client import (
    CoraAuthenticationError,
    CoraAuthorizationError,
    CoraConflictError,
    CoraHTTPError,
    CoraNotFoundError,
    CoraRecord,
    CoraRecordList,
    CoraRecordToRecordLink,
    CoraTransportError,
)

error_types = {
    401: CoraAuthenticationError,
    403: CoraAuthorizationError,
    404: CoraNotFoundError,
    409: CoraConflictError,
}


def get_incoming_links(
    record: CoraRecord, auth_token: str | None = None
) -> CoraRecordList[CoraRecordToRecordLink]:
    incoming_links_url = record.incoming_links_url
    if incoming_links_url is None:
        raise ValueError("Incoming links URL not found in record")

    headers = {"Accept": "application/vnd.cora.recordList+xml"}
    if auth_token is not None:
        headers["authToken"] = auth_token

    try:
        response = requests.get(incoming_links_url, headers=headers)
    except requests.RequestException as error:
        raise CoraTransportError(str(error)) from error

    if response.status_code != 200:
        error_type = error_types.get(response.status_code, CoraHTTPError)
        raise error_type(code=response.status_code, message=response.text)

    response_data = ET.fromstring(response.text)
    return CoraRecordList(
        from_no=int(response_data.findtext("./fromNo", "")),
        to_no=int(response_data.findtext("./toNo", "")),
        total_no=int(response_data.findtext("./totalNo", "")),
        records=[
            CoraRecordToRecordLink(link)
            for link in response_data.findall("./data/recordToRecordLink")
        ],
    )
