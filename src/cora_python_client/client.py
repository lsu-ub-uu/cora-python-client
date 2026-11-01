"""XML client API for Cora."""

import logging
import threading
import time
from typing import Any, Literal
from xml.etree.ElementTree import Element

import requests

from cora_python_client import (
    _create_record,
    _delete_record,
    _get_deployment_info,
    _get_incoming_links,
    _get_record,
    _list_records,
    _search_records,
    _update_record,
    _upload_binary,
    _validate_record,
)
from cora_python_client.auth.app_token_client import AppTokenClient
from cora_python_client.auth.login_error import LoginError
from cora_python_client.record import Record
from cora_python_client.record_list import RecordList
from cora_python_client.record_to_record_link import RecordToRecordLink

logger = logging.getLogger(__name__)


class CoraClient:
    """Client for Cora REST API."""

    def __init__(self, base_url: str, *, login_url: str | None = None) -> None:
        """Connect to a REST API root and read its deployment info.

        The deployment info endpoint is ``{base_url}/rest/``. Its app-token
        login URL is used unless ``login_url`` is explicitly supplied.
        """
        self.base_url = base_url.rstrip("/")
        self.deployment_info: dict[str, Any] = _get_deployment_info.get_deployment_info(
            self.base_url
        )
        deployment_login_url = self.deployment_info.get("urls", {}).get("appTokenLogin")
        self.login_url = login_url or deployment_login_url or f"{self.base_url}/login"
        self._app_token_client: AppTokenClient | None = None
        logger.info(
            "Connected to Cora API: %s %s at %s",
            self.deployment_info.get("deploymentName", "Unknown deployment"),
            self.deployment_info.get("applicationVersion", "Unknown version"),
            self.base_url,
        )

    @property
    def auth_token(self) -> str | None:
        return (
            self._app_token_client.auth_token
            if self._app_token_client is not None
            else None
        )

    def login_with_app_token(
        self, *, login_id: str, app_token: str | None = None
    ) -> None:
        """Authenticate with an apptoken or a matching deployment example user.

        If no app token is provided, the method will attempt to find
        a matching example user in the deployment info.
        """
        if app_token is None:
            app_token = self._find_example_app_token(login_id)
        app_token_client = AppTokenClient(
            dependencies={"requests": requests, "time": time, "threading": threading}
        )
        app_token_client.login(
            {"login_url": self.login_url, "login_id": login_id, "app_token": app_token}
        )
        if self._app_token_client is not None:
            self._app_token_client.timer.cancel()
        self._app_token_client = app_token_client

    def _find_example_app_token(self, login_id: str) -> str:
        for user in self.deployment_info.get("exampleUsers", []):
            if (
                user.get("type") == "appTokenLogin"
                and user.get("loginId") == login_id
                and user.get("appToken")
            ):
                return user["appToken"]
        raise LoginError(
            f"No application token provided and no matching appTokenLogin "
            f"example user found for login ID '{login_id}'"
        )

    def get_record(self, *, record_type: str, record_id: str) -> Record:
        """Read a single record.

        Missing records use NotFoundError.
        """
        return _get_record.get_record(
            self.base_url, record_type, record_id, self.auth_token
        )

    def get_incoming_links(self, record: Record) -> RecordList[RecordToRecordLink]:
        """Return incoming record links and their pagination metadata."""
        return _get_incoming_links.get_incoming_links(record, self.auth_token)

    def list_records(self, *, record_type: str) -> RecordList[Record]:
        """Return a page of records and its pagination metadata."""
        return _list_records.list_records(self.base_url, record_type, self.auth_token)

    def search_records(
        self, *, search_id: str, search_data: Element
    ) -> RecordList[Record]:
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
