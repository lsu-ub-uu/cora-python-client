"""Cora record representation."""

from dataclasses import dataclass
from xml.etree.ElementTree import Element


@dataclass
class Record:
    """A record ID and the complete XML record, including action links."""

    xml: Element

    @property
    def data_group(self) -> Element:
        data_group = self.xml.find("./data/*")
        if data_group is None:
            raise ValueError("Data group not found in record")
        return data_group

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

    @property
    def read_url(self) -> str | None:
        return self.xml.findtext("./actionLinks/read/url") or None

    @property
    def update_url(self) -> str | None:
        return self.xml.findtext("./actionLinks/update/url") or None

    @property
    def delete_url(self) -> str | None:
        return self.xml.findtext("./actionLinks/delete/url") or None

    @property
    def incoming_links_url(self) -> str | None:
        return self.xml.findtext("./actionLinks/incomingLinks/url") or None
