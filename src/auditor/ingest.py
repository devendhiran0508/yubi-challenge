"""Reads calls from a JSONL file, one call per line."""
import json
from collections.abc import Iterator

from auditor.models import Call


def read_lines(path: str) -> Iterator[tuple[int, str]]:
    with open(path, encoding="utf-8") as f:
        for number, line in enumerate(f, 1):
            if line.strip():
                yield number, line


def parse(line: str) -> tuple[Call, dict]:
    """Returns the call and the whole record (which may carry test labels)."""
    record = json.loads(line)
    return Call.model_validate(record["call"]), record
