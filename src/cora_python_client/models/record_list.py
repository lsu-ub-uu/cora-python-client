"""Cora record-list representation."""

from dataclasses import dataclass
from typing import Generic, TypeVar

from cora_python_client import CoraRecord

T = TypeVar("T")


@dataclass
class CoraRecordList(Generic[T]):
    """A page of records and its position in the full result set."""

    from_no: int
    to_no: int
    total_no: int
    records: list[T]
