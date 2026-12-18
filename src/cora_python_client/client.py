"""XML client API for Cora."""

import logging
import threading
import time
from typing import Any, Literal
from xml.etree.ElementTree import Element

import requests

from cora_python_client import operations
from cora_python_client.auth.app_token_client import AppTokenClient
from cora_python_client.auth.login_error import CoraLoginError
from cora_python_client import CoraRecord, CoraRecordList, CoraRecordToRecordLink
from cora_python_client.errors import CoraConnectionError, CoraError

logger = logging.getLogger(__name__)


class CoraClient:
    """Client for Cora REST API."""

    def __init__(self, base_url: str) -> None:
        """Connect to a deployment root and read its deployment info.

        The REST API root is ``{base_url}/rest``. Its app-token login URL is
        read from deployment info, falling back to ``{base_url}/login``.
        """
        if not base_url:
            raise TypeError("base_url is required")

        self.base_url = base_url.rstrip("/")
        self.rest_url = f"{self.base_url}/rest"
        try:
            self.deployment_info: dict[str, Any] = operations.get_deployment_info(
                self.rest_url
            )
        except CoraError as error:
            raise CoraConnectionError(
                f"Could not connect to Cora at {self.rest_url}. Check that the "
                "base URL is correct and that the backend is available."
            ) from error
        deployment_login_url = self.deployment_info.get("urls", {}).get("appTokenLogin")
        self.login_url = deployment_login_url or f"{self.base_url}/login"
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
        logger.info("Logged in with app token for login ID: %s", login_id)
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
        raise CoraLoginError(
            f"No application token provided and no matching appTokenLogin "
            f"example user found for login ID '{login_id}'"
        )

    def get_record(self, *, record_type: str, record_id: str) -> CoraRecord:
        """Read a single record.

        Missing records use CoraNotFoundError.
        """
        return operations.get_record(
            self.rest_url, record_type, record_id, self.auth_token
        )

    def get_incoming_links(
        self, record: CoraRecord
    ) -> CoraRecordList[CoraRecordToRecordLink]:
        """Return incoming record links and their pagination metadata."""
        return operations.get_incoming_links(record, self.auth_token)

    def list_records(self, *, record_type: str) -> CoraRecordList[CoraRecord]:
        """Return a page of records and its pagination metadata."""
        return operations.list_records(self.rest_url, record_type, self.auth_token)

    def search_records(
        self, *, search_id: str, search_data: Element
    ) -> CoraRecordList[CoraRecord]:
        """Search using a Cora search ID and an XML search data group.

        Return matching records and their pagination metadata.
        """
        return operations.search_records(
            self.rest_url, search_id, search_data, self.auth_token
        )

    def create_record(self, data_group: Element, *, record_type: str) -> CoraRecord:
        """Create from a data group and return the record, without automatic retries.

        Conflicts use CoraConflictError.
        """
        return operations.create_record(
            self.rest_url, data_group, record_type, self.auth_token
        )

    def update_record(self, record: CoraRecord) -> CoraRecord:
        """Update a record using its action links and return the updated record.

        Edit the data group under record.xml's data element before calling this method.
        """
        return operations.update_record(record, self.auth_token)

    def index_record(self, record: CoraRecord) -> CoraRecord:
        """Re-index a record using its index action link."""
        return operations.index_record(record, self.auth_token)

    def delete_record(self, record: CoraRecord) -> None:
        """Delete a record using its delete action link.

        Missing delete URLs use ValueError; missing records use CoraNotFoundError.
        """
        operations.delete_record(record, self.auth_token)

    def create_and_upload_binary(
        self,
        *,
        visibility: Literal["published", "unpublished"],
        host_record_type: str,
        host_record_id: str,
        original_file_name: str,
        data: bytes,
    ) -> CoraRecord:
        """Create a binary record, upload its data, and return the binary record.

        Upload failures expose the created record on CoraUploadError.binary_record.
        """
        return operations.upload_binary(
            self.rest_url,
            visibility,
            host_record_type,
            host_record_id,
            original_file_name,
            data,
            self.auth_token,
        )

    def validate_record(self, data_group: Element, *, record_type: str) -> None:
        """Validate a data group, returning None or raising CoraValidationError.

        Request failures are distinct from invalid data and use request errors.
        """
        return operations.validate_record(
            self.rest_url, data_group, record_type, self.auth_token
        )
