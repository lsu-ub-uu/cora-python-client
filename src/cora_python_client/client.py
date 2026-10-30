"""XML client API for Cora."""

from xml.etree.ElementTree import Element


class CoraClient:
    """Client for Cora records and data groups."""

    def __init__(self, base_url: str, *, login_url: str | None = None) -> None:
        """Use a deployment root URL, optionally overriding the login endpoint.

        The record endpoint is base_url + /rest/record/ and the login
        endpoint is base_url + /login/rest/apptoken. No login is implicit.
        """
        raise NotImplementedError

    def log_in_with_app_token(self, *, login_id: str, app_token: str) -> None:
        """Authenticate with an application token; failures use AuthenticationError."""
        raise NotImplementedError

    def get_record(self, *, record_type: str, record_id: str) -> Element:
        """Return a record including its data group and action links.

        Missing records use NotFoundError.
        """
        raise NotImplementedError

    def list_records(self, *, record_type: str) -> list[Element]:
        """Return records of the requested type."""
        raise NotImplementedError

    def search_records(self, *, search_id: str, search_data: Element) -> list[Element]:
        """Search using a Cora search ID and an XML search data group.

        Return matching records, or an empty list when nothing matches.
        """
        raise NotImplementedError

    def create_record(self, data_group: Element, *, record_type: str) -> Element:
        """Create from a data group and return the record, without automatic retries.

        Conflicts use ConflictError.
        """
        raise NotImplementedError

    def update_record(self, record: Element) -> Element:
        """Update a record using its action links and return the updated record.

        Edit the record's data group under data before calling this method.
        """
        raise NotImplementedError

    def delete_record(self, *, record_type: str, record_id: str) -> None:
        """Delete a record by type and ID; missing records use NotFoundError."""
        raise NotImplementedError

    def upload_binary(
        self, binary_record: Element, *, file_name: str, data: bytes
    ) -> None:
        """Upload file bytes using the binary record's upload action link."""
        raise NotImplementedError

    def validate_record(self, data_group: Element, *, record_type: str) -> None:
        """Validate a data group, returning None or raising ValidationError.

        Request failures are distinct from invalid data and use request errors.
        """
        raise NotImplementedError
