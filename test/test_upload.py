import hashlib
from xml.etree import ElementTree as ET

import pytest

from cora_python_client import CoraRecord


def test_upload_creates_binary_record_then_uploads_data(
    requests_mock, cora_client_authenticated
):
    data = b"binary file contents"
    upload_url = "http://test.com/binary/someBinaryId/upload"
    requests_mock.post(
        f"{cora_client_authenticated.rest_url}/record/binary",
        status_code=201,
        text=f"""<record>
            <data><binary><recordInfo>
                <id>someBinaryId</id>
                <type><linkedRecordId>binary</linkedRecordId></type>
            </recordInfo></binary></data>
            <actionLinks><upload><url>{upload_url}</url></upload></actionLinks>
        </record>""",
        request_headers={
            "Content-Type": "application/vnd.cora.recordgroup+xml",
            "Accept": "application/vnd.cora.record+xml",
            "authToken": cora_client_authenticated.auth_token,
        },
    )
    requests_mock.post(
        upload_url,
        status_code=200,
        request_headers={"authToken": cora_client_authenticated.auth_token},
    )

    binary_record = cora_client_authenticated.create_and_upload_binary(
        visibility="published",
        host_record_type="diva-oldRecord",
        host_record_id="oldRecordId",
        original_file_name="archive&source.xml",
        data=data,
    )

    assert isinstance(binary_record, CoraRecord)
    assert binary_record.id == "someBinaryId"
    assert requests_mock.call_count == 4  # deployment info, login, create, upload

    create_request, upload_request = requests_mock.request_history[-2:]
    binary_data = ET.fromstring(create_request.body)
    assert binary_data.findtext("./recordInfo/visibility") == "published"
    assert binary_data.findtext("./recordInfo/hostRecord/linkedRecordType") == (
        "diva-oldRecord"
    )
    assert binary_data.findtext("./recordInfo/hostRecord/linkedRecordId") == (
        "oldRecordId"
    )
    assert binary_data.findtext("./originalFileName") == "archive&source.xml"
    assert binary_data.findtext("./expectedFileSize") == str(len(data))
    assert (
        binary_data.findtext("./expectedChecksum") == hashlib.sha512(data).hexdigest()
    )
    assert upload_request.url == upload_url
    assert upload_request.method == "POST"
    upload_body = upload_request.body
    assert b"archive&source.xml" in upload_body
    assert b"application/octet-stream" in upload_body
    assert data in upload_body


def test_upload_rejects_unsupported_visibility_without_requests(
    requests_mock, cora_client
):
    with pytest.raises(
        ValueError, match="visibility must be 'published' or 'unpublished'"
    ):
        cora_client.create_and_upload_binary(
            visibility="private",
            host_record_type="diva-oldRecord",
            host_record_id="oldRecordId",
            original_file_name="archive.xml",
            data=b"binary file contents",
        )

    assert requests_mock.call_count == 1
    assert requests_mock.last_request.url == f"{cora_client.base_url}/rest/"
