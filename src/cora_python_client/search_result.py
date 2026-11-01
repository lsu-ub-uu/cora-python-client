"""Search result representation."""

from dataclasses import dataclass

from cora_python_client.record import Record


@dataclass
class SearchResult:
    """A page of matching records and its position in the full result set."""

    from_no: int
    to_no: int
    total_no: int
    records: list[Record]
