import hashlib
from typing import Literal
from xml.sax.saxutils import escape
from xml.etree import ElementTree as ET

import requests
from xml.etree.ElementTree import Element
from cora_python_client.operations import _create_record
from cora_python_client.errors import CoraUploadError
from cora_python_client import CoraRecord


def upload_binary(
    base_url: str,
    visibility: Literal["published", "unpublished"],
    host_record_type: str,
    host_record_id: str,
    original_file_name: str,
    data: bytes,
    auth_token: str | None = None,
) -> CoraRecord:
    if visibility not in ("published", "unpublished"):
        raise ValueError("visibility must be 'published' or 'unpublished'")

    binary_record_data = _create_binary_record_data(
        visibility,
        host_record_type,
        host_record_id,
        original_file_name,
        data,
    )
    binary_record = _create_record.create_record(
        base_url, binary_record_data, "binary", auth_token
    )
    upload_url = binary_record.xml.findtext("./actionLinks/upload/url")
    if upload_url is None:
        raise CoraUploadError(
            "Upload URL not found in binary record", binary_record=binary_record
        )

    headers = {"authToken": auth_token} if auth_token is not None else {}
    try:
        response = requests.post(
            upload_url,
            files={"file": (original_file_name, data, "application/octet-stream")},
            headers=headers,
        )
    except requests.RequestException as error:
        raise CoraUploadError(str(error), binary_record=binary_record) from error

    if response.status_code != 200:
        raise CoraUploadError(
            response.text,
            binary_record=binary_record,
            status=response.status_code,
        )
    return binary_record


def _create_binary_record_data(
    visibility: str,
    host_record_type: str,
    host_record_id: str,
    original_file_name: str,
    data: bytes,
) -> Element:
    return ET.fromstring(f"""
        <binary type="generic">
            <recordInfo>
                <dataDivider>
                    <linkedRecordType>system</linkedRecordType>
                    <linkedRecordId>divaData</linkedRecordId>
                </dataDivider>
                <validationType>
                    <linkedRecordType>validationType</linkedRecordType>
                    <linkedRecordId>genericBinary</linkedRecordId>
                </validationType>
                <visibility>{escape(visibility)}</visibility>
                <hostRecord>
                    <linkedRecordType>{escape(host_record_type)}</linkedRecordType>
                    <linkedRecordId>{escape(host_record_id)}</linkedRecordId>
                </hostRecord>
                <status>created</status>
            </recordInfo>
            <originalFileName>{escape(original_file_name)}</originalFileName>
            <expectedFileSize>{len(data)}</expectedFileSize>
            <expectedChecksum>{hashlib.sha512(data).hexdigest()}</expectedChecksum>
        </binary>
    """)
