"""Cora record representation."""

from dataclasses import dataclass
from xml.etree import ElementTree as ET
from xml.etree.ElementTree import Element


@dataclass(init=False)
class CoraRecord:
    """A record with its complete XML, including action links.

    XML strings are parsed during construction. Existing elements are retained
    without copying.
    """

    xml: Element

    def __init__(self, xml: Element | str) -> None:
        self.xml = ET.fromstring(xml) if isinstance(xml, str) else xml

    def __repr__(self) -> str:
        return f"CoraRecord(type={self.type!r}, id={self.id!r})"

    @property
    def data(self) -> Element:
        """Return the main data group of the record."""
        data = self.xml.find("./data/*")
        if data is None:
            raise ValueError("Data group not found in record")
        return data

    @property
    def id(self) -> str:
        """Return the record ID."""
        record_id = self.xml.findtext("./data/*/recordInfo/id")
        if record_id is None:
            raise ValueError("Record XML is missing its ID")
        return record_id

    @property
    def type(self) -> str:
        """Return the record type."""
        record_type = self.xml.findtext("./data/*/recordInfo/type/linkedRecordId")
        if record_type is None:
            raise ValueError("Record XML is missing its type")
        return record_type

    @property
    def validation_type(self) -> str:
        """Return the record's validation type ID."""
        validation_type = self.xml.findtext(
            "./data/*/recordInfo/validationType/linkedRecordId"
        )
        if validation_type is None:
            raise ValueError("Record XML is missing its validation type")
        return validation_type

    @property
    def data_divider(self) -> str:
        """Return the record's data divider ID."""
        data_divider = self.xml.findtext(
            "./data/*/recordInfo/dataDivider/linkedRecordId"
        )
        if data_divider is None:
            raise ValueError("Record XML is missing its data divider")
        return data_divider

    @property
    def created_by(self) -> str:
        """Return the ID of the user that created the record."""
        created_by = self.xml.findtext(
            "./data/*/recordInfo/createdBy/linkedRecordId"
        )
        if created_by is None:
            raise ValueError("Record XML is missing its creator")
        return created_by

    @property
    def ts_created(self) -> str:
        """Return the record's creation timestamp."""
        ts_created = self.xml.findtext("./data/*/recordInfo/tsCreated")
        if ts_created is None:
            raise ValueError("Record XML is missing its creation timestamp")
        return ts_created

    @property
    def permission_unit(self) -> str | None:
        """Return the permission unit ID, when present."""
        return self.xml.findtext(
            "./data/*/recordInfo/permissionUnit/linkedRecordId"
        )

    @property
    def visibility(self) -> str | None:
        """Return the record's visibility, when present."""
        return self.xml.findtext("./data/*/recordInfo/visibility")

    @property
    def ts_visibility(self) -> str | None:
        """Return the visibility timestamp, when present."""
        return self.xml.findtext("./data/*/recordInfo/tsVisibility")

    @property
    def in_trash_bin(self) -> str | None:
        """Return the record's trash-bin marker, when present."""
        return self.xml.findtext("./data/*/recordInfo/inTrashBin")

    @property
    def urn(self) -> str | None:
        """Return the record URN, when present."""
        return self.xml.findtext("./data/*/recordInfo/urn")

    @property
    def updated(self) -> str:
        """Return the ID of the user that most recently updated the record."""
        updated_by = self.xml.findall(
            "./data/*/recordInfo/updated/updatedBy/linkedRecordId"
        )
        if not updated_by or updated_by[-1].text is None:
            raise ValueError("Record XML is missing its updater")
        return updated_by[-1].text

    @property
    def ts_updated(self) -> str:
        """Return the record's latest update timestamp."""
        timestamps = self.xml.findall("./data/*/recordInfo/updated/tsUpdated")
        if not timestamps or timestamps[-1].text is None:
            raise ValueError("Record XML is missing its update timestamp")
        return timestamps[-1].text

    @property
    def read_url(self) -> str | None:
        """Return the URL for reading the record."""
        return self.xml.findtext("./actionLinks/read/url") or None

    @property
    def update_url(self) -> str | None:
        """Return the URL for updating the record."""
        return self.xml.findtext("./actionLinks/update/url") or None

    @property
    def delete_url(self) -> str | None:
        """Return the URL for deleting the record."""
        return self.xml.findtext("./actionLinks/delete/url") or None

    @property
    def incoming_links_url(self) -> str | None:
        """Return the URL for fetching incoming links to the record."""
        return self.xml.findtext("./actionLinks/read_incoming_links/url") or None

    @property
    def index_url(self) -> str | None:
        """Return the URL for indexing the record."""
        return self.xml.findtext("./actionLinks/index/url") or None
