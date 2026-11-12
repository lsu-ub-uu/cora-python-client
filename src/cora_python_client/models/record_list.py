"""Cora record-list representation."""

from dataclasses import dataclass
from typing import Generic, TypeVar

from cora_python_client import CoraRecord

T = TypeVar("T")


@dataclass
class CoraRecordList(Generic[T]):
    """A page of records and its position in the full result set."""

    records: list[T]
    from_no: int = 0
    to_no: int = 0
    total_no: int = 0
