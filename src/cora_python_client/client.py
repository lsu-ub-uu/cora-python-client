"""XML client API for Cora."""

from xml.etree.ElementTree import Element
import threading
import time
from typing import Literal

import requests
from cora_python_client import _validate_record
from cora_python_client import _upload_binary
from cora_python_client import _get_incoming_links

from cora_python_client.auth.app_token_client import AppTokenClient
from cora_python_client.record import Record
from cora_python_client.search_result import SearchResult
from cora_python_client import (
    _get_record,
    _list_records,
    _search_records,
    _delete_record,
    _create_record,
    _update_record,
)


class CoraClient:
    """Client for Cora records and data groups."""

    def __init__(self, base_url: str, *, login_url: str | None = None) -> None:
        """Use a deployment root URL, optionally overriding the login endpoint.

        The rest endpoint is base_url + /rest and the login
        endpoint is base_url + /login. No login is implicit.
        """
        self.base_url = base_url
        self.login_url = login_url or f"{base_url}/login"
        self._app_token_client: AppTokenClient | None = None

    @property
    def auth_token(self) -> str | None:
        return (
            self._app_token_client.auth_token
            if self._app_token_client is not None
            else None
        )

    def login(self, *, login_id: str, app_token: str) -> None:
        """Authenticate with an application token; failures use LoginError."""
        app_token_client = AppTokenClient(
            dependencies={"requests": requests, "time": time, "threading": threading}
        )
        app_token_client.login(
            {"login_url": self.login_url, "login_id": login_id, "app_token": app_token}
        )
        if self._app_token_client is not None:
            self._app_token_client.timer.cancel()
        self._app_token_client = app_token_client

    def get_record(self, *, record_type: str, record_id: str) -> Record:
        """Return a record including its data group and action links.

        Missing records use NotFoundError.
        """
        return _get_record.get_record(
            self.base_url, record_type, record_id, self.auth_token
        )

    def get_incoming_links(self, record: Record) -> list[Element]:
        """Return the record links that point to this record."""
        return _get_incoming_links.get_incoming_links(record, self.auth_token)

    def list_records(self, *, record_type: str) -> list[Record]:
        """Return complete records of the requested type, or an empty list."""
        return _list_records.list_records(self.base_url, record_type, self.auth_token)

    def search_records(self, *, search_id: str, search_data: Element) -> SearchResult:
        """Search using a Cora search ID and an XML search data group.

        Return matching records and their pagination metadata.
        """
        return _search_records.search_records(
            self.base_url, search_id, search_data, self.auth_token
        )

    def create_record(self, data_group: Element, *, record_type: str) -> Record:
        """Create from a data group and return the record, without automatic retries.

        Conflicts use ConflictError.
        """
        return _create_record.create_record(
            self.base_url, data_group, record_type, self.auth_token
        )

    def update_record(self, record: Record) -> Record:
        """Update a record using its action links and return the updated record.

        Edit the data group under record.xml's data element before calling this method.
        """
        return _update_record.update_record(record, self.auth_token)

    def delete_record(self, record: Record) -> None:
        """Delete a record using its delete action link.

        Missing delete URLs use ValueError; missing records use NotFoundError.
        """
        _delete_record.delete_record(record, self.auth_token)

    def upload_binary(
        self,
        *,
        visibility: Literal["published", "unpublished"],
        host_record_type: str,
        host_record_id: str,
        original_file_name: str,
        data: bytes,
    ) -> Record:
        """Create a binary record, upload its data, and return the binary record.

        Upload failures expose the created record on UploadError.binary_record.
        """
        return _upload_binary.upload_binary(
            self.base_url,
            visibility,
            host_record_type,
            host_record_id,
            original_file_name,
            data,
            self.auth_token,
        )

    def validate_record(self, data_group: Element, *, record_type: str) -> None:
        """Validate a data group, returning None or raising ValidationError.

        Request failures are distinct from invalid data and use request errors.
        """
        return _validate_record.validate_record(
            self.base_url, data_group, record_type, self.auth_token
        )
