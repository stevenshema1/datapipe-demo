"""JSON file reading utilities.

Provides functions to parse JSON data into DataTable objects,
supporting multiple orientation formats.
"""

from __future__ import annotations

import io
import json
from typing import Any

from pipeline.core.datatable import DataTable


def read_json(filepath_or_buffer: str | io.TextIOBase, orient: str = "records") -> DataTable:
    """Read a JSON file or text stream into a DataTable.

    Args:
        filepath_or_buffer: Path to a JSON file or a text-mode IO stream.
        orient: Format of the JSON data.
            - "records": List of objects (each object becomes a row).
            - "columns": Dict mapping column names to lists of values.

    Returns:
        A DataTable populated with the parsed JSON content.

    Raises:
        ValueError: If the JSON structure does not match the specified orient.
    """
    if isinstance(filepath_or_buffer, str):
        with open(filepath_or_buffer, "r", encoding="utf-8") as f:
            data = json.load(f)
    else:
        data = json.load(filepath_or_buffer)
    return _parse_json(data, orient)


def _parse_json(data: Any, orient: str) -> DataTable:
    if orient == "records":
        if not isinstance(data, list):
            raise ValueError("JSON must be a list of objects when orient='records'")
        if not data:
            return DataTable()
        keys = list(data[0].keys())
        result: dict[str, list[Any]] = {k: [] for k in keys}
        for record in data:
            for k in keys:
                result[k].append(record.get(k))
        return DataTable(data=result)
    elif orient == "columns":
        if not isinstance(data, dict):
            raise ValueError("JSON must be a dict when orient='columns'")
        return DataTable(data=data)
    else:
        raise ValueError(f"Unsupported orient: {orient}")
