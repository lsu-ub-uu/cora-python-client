from xml.etree import ElementTree as ET

import pytest

from cora_python_client import CoraRecord


def test_record_accepts_xml_string():
    record = CoraRecord(
        "<record><data><someGroup><title>Some title</title></someGroup></data></record>"
    )

    assert isinstance(record.xml, ET.Element)
    assert record.data.findtext("./title") == "Some title"


def test_record_preserves_element_instance():
    xml = ET.fromstring("<record><data><someGroup /></data></record>")

    record = CoraRecord(xml)

    assert record.xml is xml


def test_repr_includes_record_type_and_id():
    record = CoraRecord(
        """
        <record>
            <data>
                <output>
                    <recordInfo>
                        <id>output:123</id>
                        <type><linkedRecordId>diva-output</linkedRecordId></type>
                    </recordInfo>
                </output>
            </data>
        </record>
        """
    )

    assert repr(record) == "CoraRecord(type='diva-output', id='output:123')"


def test_record_raises_parse_error_for_invalid_xml_string():
    with pytest.raises(ET.ParseError):
        CoraRecord("<record>")


def test_data_returns_record_data_group():
    data = ET.fromstring("<someGroup><title>Some title</title></someGroup>")
    record = CoraRecord(ET.Element("record"))
    data_container = ET.SubElement(record.xml, "data")
    data_container.append(data)

    assert record.data is data


def test_data_raises_value_error_when_missing():
    record = CoraRecord(ET.fromstring("<record />"))

    with pytest.raises(ValueError, match="Data group not found in record"):
        record.data


def test_validation_type_returns_record_info_validation_type_id():
    record = CoraRecord(
        ET.fromstring("""
            <record>
                <data>
                    <someGroup>
                        <recordInfo>
                            <validationType>
                                <linkedRecordType>validationType</linkedRecordType>
                                <linkedRecordId>someValidationType</linkedRecordId>
                            </validationType>
                        </recordInfo>
                    </someGroup>
                </data>
            </record>
        """)
    )

    assert record.validation_type == "someValidationType"


def test_validation_type_raises_value_error_when_missing():
    record = CoraRecord(ET.fromstring("<record><data><someGroup /></data></record>"))

    with pytest.raises(
        ValueError, match="Record XML is missing its validation type"
    ):
        record.validation_type


@pytest.mark.parametrize(
    ("property_name", "xml", "expected"),
    [
        (
            "data_divider",
            "<dataDivider><linkedRecordId>divaData</linkedRecordId></dataDivider>",
            "divaData",
        ),
        (
            "created_by",
            "<createdBy><linkedRecordId>user:1</linkedRecordId></createdBy>",
            "user:1",
        ),
        ("ts_created", "<tsCreated>2026-01-01T10:00:00Z</tsCreated>", "2026-01-01T10:00:00Z"),
    ],
)
def test_single_record_info_accessors(property_name, xml, expected):
    record = CoraRecord(
        ET.fromstring(
            f"<record><data><someGroup><recordInfo>{xml}</recordInfo>"
            "</someGroup></data></record>"
        )
    )

    assert getattr(record, property_name) == expected


def test_latest_update_accessors_return_last_update_entry():
    record = CoraRecord(
        ET.fromstring("""
            <record>
                <data>
                    <someGroup>
                        <recordInfo>
                            <updated repeatId="0">
                                <updatedBy><linkedRecordId>user:1</linkedRecordId></updatedBy>
                                <tsUpdated>2026-01-01T10:00:00Z</tsUpdated>
                            </updated>
                            <updated repeatId="1">
                                <updatedBy><linkedRecordId>user:2</linkedRecordId></updatedBy>
                                <tsUpdated>2026-01-02T10:00:00Z</tsUpdated>
                            </updated>
                        </recordInfo>
                    </someGroup>
                </data>
            </record>
        """)
    )

    assert record.updated == "user:2"
    assert record.ts_updated == "2026-01-02T10:00:00Z"


@pytest.mark.parametrize(
    ("property_name", "message"),
    [
        ("data_divider", "Record XML is missing its data divider"),
        ("created_by", "Record XML is missing its creator"),
        ("ts_created", "Record XML is missing its creation timestamp"),
        ("updated", "Record XML is missing its updater"),
        ("ts_updated", "Record XML is missing its update timestamp"),
    ],
)
def test_record_info_accessors_raise_value_error_when_missing(
    property_name, message
):
    record = CoraRecord(
        ET.fromstring("<record><data><someGroup><recordInfo /></someGroup></data></record>")
    )

    with pytest.raises(ValueError, match=message):
        getattr(record, property_name)


@pytest.mark.parametrize(
    ("property_name", "xml", "expected"),
    [
        (
            "permission_unit",
            "<permissionUnit><linkedRecordId>domain:1</linkedRecordId></permissionUnit>",
            "domain:1",
        ),
        ("visibility", "<visibility>published</visibility>", "published"),
        (
            "ts_visibility",
            "<tsVisibility>2026-01-01T10:00:00Z</tsVisibility>",
            "2026-01-01T10:00:00Z",
        ),
        ("in_trash_bin", "<inTrashBin>false</inTrashBin>", "false"),
        (
            "urn",
            "<urn>urn:nbn:se:example:1</urn>",
            "urn:nbn:se:example:1",
        ),
    ],
)
def test_optional_record_info_accessors(property_name, xml, expected):
    record = CoraRecord(
        ET.fromstring(
            f"<record><data><someGroup><recordInfo>{xml}</recordInfo>"
            "</someGroup></data></record>"
        )
    )

    assert getattr(record, property_name) == expected


@pytest.mark.parametrize(
    "property_name",
    ["permission_unit", "visibility", "ts_visibility", "in_trash_bin", "urn"],
)
def test_optional_record_info_accessors_return_none_when_missing(property_name):
    record = CoraRecord(
        ET.fromstring("<record><data><someGroup><recordInfo /></someGroup></data></record>")
    )

    assert getattr(record, property_name) is None


@pytest.mark.parametrize(
    ("action", "property_name"),
    [
        ("read", "read_url"),
        ("update", "update_url"),
        ("delete", "delete_url"),
        ("read_incoming_links", "incoming_links_url"),
    ],
)
def test_action_link_url_returns_url(action, property_name):
    record = CoraRecord(ET.fromstring(f"""<record>
        <actionLinks>
            <{action}><url>https://example.org/action</url></{action}>
        </actionLinks>
    </record>"""))

    assert getattr(record, property_name) == "https://example.org/action"


@pytest.mark.parametrize(
    ("action", "property_name"),
    [
        ("read", "read_url"),
        ("update", "update_url"),
        ("delete", "delete_url"),
        ("incomingLinks", "incoming_links_url"),
    ],
)
@pytest.mark.parametrize(
    "xml_template",
    [
        "<record />",
        "<record><actionLinks /></record>",
        "<record><actionLinks><{action} /></actionLinks></record>",
        "<record><actionLinks><{action}><url /></{action}></actionLinks></record>",
    ],
)
def test_action_link_url_returns_none_when_missing_or_empty(
    action, property_name, xml_template
):
    record = CoraRecord(ET.fromstring(xml_template.format(action=action)))

    assert getattr(record, property_name) is None


def test_action_link_url_reflects_xml_changes():
    record = CoraRecord(ET.fromstring("""<record>
        <actionLinks><delete><url>https://example.org/original</url></delete></actionLinks>
    </record>"""))
    assert record.delete_url == "https://example.org/original"

    url = record.xml.find("./actionLinks/delete/url")
    assert url is not None
    url.text = "https://example.org/changed"

    assert record.delete_url == "https://example.org/changed"


def test_index_url_returns_index_action_link_url():
    record = CoraRecord(
        ET.fromstring("""
            <record>
                <actionLinks>
                    <index><url>https://example.org/workOrder</url></index>
                </actionLinks>
            </record>
        """)
    )

    assert record.index_url == "https://example.org/workOrder"


def test_index_url_returns_none_when_action_link_is_missing():
    assert CoraRecord("<record />").index_url is None
