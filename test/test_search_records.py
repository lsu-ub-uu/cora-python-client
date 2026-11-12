import xml.etree.ElementTree as ET
from urllib.parse import parse_qs, urlsplit

from cora_python_client import CoraRecordList


def test_search_records_returns_records_and_pagination_metadata(
    requests_mock, cora_client
):
    search_data = ET.fromstring(
        "<search><include>\u00c5ngstr\u00f6m &amp; + ?</include></search>"
    )
    requests_mock.get(
        f"{cora_client.rest_url}/record/searchResult/someSearch",
        text="""<dataList>
            <fromNo>0</fromNo>
            <toNo>1</toNo>
            <totalNo>3</totalNo>
            <data>
                <record>
                    <data><someGroup><recordInfo>
                        <id>firstRecord</id>
                        <type><linkedRecordId>someRecordType</linkedRecordId></type>
                    </recordInfo></someGroup></data>
                </record>
                <record>
                    <data><someGroup><recordInfo>
                        <id>secondRecord</id>
                        <type><linkedRecordId>someRecordType</linkedRecordId></type>
                    </recordInfo></someGroup></data>
                </record>
            </data>
        </dataList>""",
    )

    result = cora_client.search_records(search_id="someSearch", search_data=search_data)

    assert isinstance(result, CoraRecordList)
    assert result.from_no == 0
    assert result.to_no == 1
    assert result.total_no == 3
    assert [record.id for record in result.records] == ["firstRecord", "secondRecord"]
    assert requests_mock.last_request.headers["Accept"] == (
        "application/vnd.cora.recordList+xml"
    )
    requested_search_data = parse_qs(urlsplit(requests_mock.last_request.url).query)[
        "searchData"
    ][0]
    assert requested_search_data.startswith('<?xml version="1.0" encoding="UTF-8"?>\n')
    assert ET.tostring(
        ET.fromstring(requested_search_data), encoding="unicode"
    ) == ET.tostring(search_data, encoding="unicode")
