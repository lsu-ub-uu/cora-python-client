from xml.etree import ElementTree as ET
from xml.etree.ElementTree import Element


def serialize_xml(data_group: Element) -> bytes:
    return b'<?xml version="1.0" encoding="UTF-8"?>\n' + ET.tostring(
        data_group, encoding="UTF-8", xml_declaration=False
    )
