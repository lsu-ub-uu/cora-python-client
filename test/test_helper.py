import xml.dom.minidom
import xml.etree.ElementTree as ET


def assert_equal_for_xml_and_xml_string(actual_xml, expected_xml):
    assert actual_xml is not None, "Actual XML is None"
    assert expected_xml is not None, "Expected XML is None"

    expected_as_xml = ET.fromstring(expected_xml)
    expected_normalized = _pretty_print_xml_string(
        _normalize_xml_string(expected_as_xml)
    )
    actual_xml_normalized = _pretty_print_xml_string(_normalize_xml_string(actual_xml))

    assert actual_xml_normalized == expected_normalized


def _normalize_xml_string(xml):
    if isinstance(xml, str):
        root = ET.fromstring(xml)
    else:
        root = xml

    def canonicalize(element):
        attributes = " ".join(
            f'{name}="{value}"' for name, value in sorted(element.attrib.items())
        )
        start_tag = f"<{element.tag}{(' ' + attributes) if attributes else ''}>"
        text = (element.text or "").strip()
        children = "".join(canonicalize(child) for child in element)
        end_tag = f"</{element.tag}>"
        return f"{start_tag}{text}{children}{end_tag}"

    return canonicalize(root)


def _pretty_print_xml_string(xml_string: str) -> str:
    reparsed = xml.dom.minidom.parseString(xml_string)
    pretty_xml = reparsed.toprettyxml(indent="  ")
    lines = [line for line in pretty_xml.split("\n")[1:] if line.strip()]
    return '<?xml version="1.0" encoding="UTF-8"?>\n' + "\n".join(lines)
