"""Cora record-to-record link representation."""

from dataclasses import dataclass
from xml.etree.ElementTree import Element


@dataclass
class CoraRecordToRecordLink:
    """A directed link between two Cora records."""

    xml: Element

    @property
    def from_record_type(self) -> str:
        return self._required_text("./from/linkedRecordType", "from record type")

    @property
    def from_record_id(self) -> str:
        return self._required_text("./from/linkedRecordId", "from record ID")

    @property
    def from_read_url(self) -> str | None:
        return self.xml.findtext("./from/actionLinks/read/url") or None

    @property
    def to_record_type(self) -> str:
        return self._required_text("./to/linkedRecordType", "to record type")

    @property
    def to_record_id(self) -> str:
        return self._required_text("./to/linkedRecordId", "to record ID")

    def _required_text(self, path: str, field_name: str) -> str:
        value = self.xml.findtext(path)
        if value is None:
            raise ValueError(f"Record-to-record link is missing its {field_name}")
        return value
