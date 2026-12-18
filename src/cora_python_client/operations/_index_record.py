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
from cora_python_client.operations._serialize_xml import serialize_xml

error_types = {
    401: CoraAuthenticationError,
    403: CoraAuthorizationError,
    404: CoraNotFoundError,
    409: CoraConflictError,
}


def index_record(record: CoraRecord, auth_token: str | None = None) -> CoraRecord:
    action = record.xml.find("./actionLinks/index")
    if action is None:
        raise ValueError("Index action link not found in record")

    request_url = action.findtext("./url")
    if not request_url:
        raise ValueError("Index URL not found in action link")
    request_method = action.findtext("./requestMethod")
    if not request_method:
        raise ValueError("Request method not found in index action link")
    content_type = action.findtext("./contentType")
    if not content_type:
        raise ValueError("Content-Type not found in index action link")
    accept = action.findtext("./accept")
    if not accept:
        raise ValueError("Accept not found in index action link")
    request_body = _create_index_work_order(record)

    headers = {"Content-Type": content_type, "Accept": accept}
    if auth_token is not None:
        headers["authToken"] = auth_token

    try:
        response = requests.request(
            request_method,
            request_url,
            headers=headers,
            data=serialize_xml(request_body),
        )
    except requests.RequestException as error:
        raise CoraTransportError(str(error)) from error

    if response.status_code != 201:
        error_type = error_types.get(response.status_code, CoraHTTPError)
        raise error_type(code=response.status_code, message=response.text)

    return CoraRecord(ET.fromstring(response.text))


def _create_index_work_order(record: CoraRecord) -> ET.Element:
    work_order = ET.Element("workOrder")
    ET.SubElement(work_order, "type").text = "index"
    ET.SubElement(work_order, "recordId").text = record.id
    record_type = ET.SubElement(work_order, "recordType")
    ET.SubElement(record_type, "linkedRecordType").text = "recordType"
    ET.SubElement(record_type, "linkedRecordId").text = record.type
    return work_order
