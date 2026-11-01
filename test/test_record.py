from xml.etree import ElementTree as ET

import pytest

from cora_python_client import Record


@pytest.mark.parametrize(
    ("action", "property_name"),
    [
        ("read", "read_url"),
        ("update", "update_url"),
        ("delete", "delete_url"),
        ("incomingLinks", "incoming_links_url"),
    ],
)
def test_action_link_url_returns_url(action, property_name):
    record = Record(ET.fromstring(f"""<record>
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
    record = Record(ET.fromstring(xml_template.format(action=action)))

    assert getattr(record, property_name) is None


def test_action_link_url_reflects_xml_changes():
    record = Record(ET.fromstring("""<record>
        <actionLinks><delete><url>https://example.org/original</url></delete></actionLinks>
    </record>"""))
    assert record.delete_url == "https://example.org/original"

    url = record.xml.find("./actionLinks/delete/url")
    assert url is not None
    url.text = "https://example.org/changed"

    assert record.delete_url == "https://example.org/changed"
