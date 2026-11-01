"""Cora record representation."""

from dataclasses import dataclass
from xml.etree.ElementTree import Element


@dataclass
class Record:
    """A record ID and the complete XML record, including action links."""

    xml: Element

    @property
    def id(self) -> str:
        record_id = self.xml.findtext("./data/*/recordInfo/id")
        if record_id is None:
            raise ValueError("Record XML is missing its ID")
        return record_id

    @property
    def type(self) -> str:
        record_type = self.xml.findtext("./data/*/recordInfo/type/linkedRecordId")
        if record_type is None:
            raise ValueError("Record XML is missing its type")
        return record_type
