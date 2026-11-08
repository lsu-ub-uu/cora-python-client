import requests
from xml.etree import ElementTree as ET
from xml.etree.ElementTree import Element
from cora_python_client.errors import (
    CoraAuthenticationError,
    CoraAuthorizationError,
    CoraConflictError,
    CoraHTTPError,
    CoraNotFoundError,
    CoraTransportError,
    CoraValidationError,
)

error_types = {
    401: CoraAuthenticationError,
    403: CoraAuthorizationError,
    404: CoraNotFoundError,
    409: CoraConflictError,
}


def validate_record(
    base_url: str, data_group: Element, record_type: str, auth_token: str | None = None
) -> None:
    headers = {
        "Content-Type": "application/vnd.cora.workorder+xml",
        "Accept": "application/vnd.cora.record+xml",
    }
    if auth_token is not None:
        headers["authToken"] = auth_token

    work_order = _create_validation_order(data_group, record_type)
    request_body = ET.tostring(work_order, encoding="utf-8", xml_declaration=True)
    try:
        response = requests.post(
            f"{base_url}/record/workOrder", headers=headers, data=request_body
        )
    except requests.RequestException as error:
        raise CoraTransportError(str(error)) from error

    if response.status_code != 200:
        error_type = error_types.get(response.status_code, CoraHTTPError)
        raise error_type(code=response.status_code, message=response.text)

    response_data = ET.fromstring(response.text)
    valid = response_data.findtext(".//valid")
    if valid not in ("true", "false"):
        raise ValueError("Validation result not found in response")
    if valid == "false":
        errors = [
            message.text
            for message in response_data.findall(".//errorMessage")
            if message.text
        ]
        raise CoraValidationError(errors)


def _create_validation_order(data_group: Element, record_type: str) -> Element:
    work_order = ET.fromstring(f"""
        <workOrder>
            <order>
                <validationOrder>
                    <recordInfo>
                        <dataDivider>
                            <linkedRecordType>system</linkedRecordType>
                            <linkedRecordId>divaData</linkedRecordId>
                        </dataDivider>
                        <validationType>
                            <linkedRecordType>validationType</linkedRecordType>
                            <linkedRecordId>validationOrder</linkedRecordId>
                        </validationType>
                    </recordInfo>
                    <recordType>
                        <linkedRecordType>recordType</linkedRecordType>
                        <linkedRecordId>{record_type}</linkedRecordId>
                    </recordType>
                    <validateLinks>false</validateLinks>
                    <metadataToValidate>new</metadataToValidate>
                </validationOrder>
            </order>
        </workOrder>
    """)
    record = ET.SubElement(work_order, "record")
    record.append(data_group)
    return work_order
