"""Operations used by CoraClient."""

from cora_python_client.operations._create_record import create_record
from cora_python_client.operations._delete_record import delete_record
from cora_python_client.operations._get_deployment_info import get_deployment_info
from cora_python_client.operations._get_incoming_links import get_incoming_links
from cora_python_client.operations._get_record import get_record
from cora_python_client.operations._index_record import index_record
from cora_python_client.operations._list_records import list_records
from cora_python_client.operations._search_records import search_records
from cora_python_client.operations._update_record import update_record
from cora_python_client.operations._upload_binary import upload_binary
from cora_python_client.operations._validate_record import validate_record

__all__ = [
    "create_record",
    "delete_record",
    "get_deployment_info",
    "get_incoming_links",
    "get_record",
    "index_record",
    "list_records",
    "search_records",
    "update_record",
    "upload_binary",
    "validate_record",
]
