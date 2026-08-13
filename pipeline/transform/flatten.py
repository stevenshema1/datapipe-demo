"""Flatten nested JSON / dict columns into separate columns.

Provides a single public function that expands a column containing
JSON strings or dict objects into multiple typed columns.
"""

from __future__ import annotations

import json
from typing import Any

from pipeline.core.datatable import DataTable


def flatten_json_column(table: DataTable, column: str, sep: str = "_") -> DataTable:
    """Flatten a column of JSON strings or dicts into separate columns.

    Nested dicts are recursively flattened using the separator *sep*.
    The original column is dropped and replaced by the flattened keys.

    Args:
        table: Input DataTable.
        column: Name of the column containing JSON / dict values.
        sep: Separator used between nested key levels.

    Returns:
        A new DataTable with the flattened columns inserted.
    """
    col_data = table.get_column(column)
    parsed = []
    max_depth_keys: set[str] = set()

    for v in col_data:
        if v is None:
            parsed.append({})
            continue
        if isinstance(v, str):
            try:
                obj = json.loads(v)
            except (json.JSONDecodeError, ValueError):
                parsed.append({})
                continue
        else:
            obj = v
        if not isinstance(obj, dict):
            parsed.append({})
            continue
        flat = _flatten_dict(obj, sep=sep)
        parsed.append(flat)
        max_depth_keys.update(flat.keys())

    sorted_keys = sorted(max_depth_keys)
    result = table.copy()
    result.drop_column(column)

    for key in sorted_keys:
        new_col = [d.get(key, None) for d in parsed]
        result.add_column(f"{column}{sep}{key}" if sep else key, new_col)

    return result


def _flatten_dict(d: dict[str, Any], parent_key: str = "", sep: str = "_") -> dict[str, Any]:
    items: dict[str, Any] = {}
    for k, v in d.items():
        new_key = f"{parent_key}{sep}{k}" if parent_key else k
        if isinstance(v, dict):
            items.update(_flatten_dict(v, new_key, sep=sep))
        else:
            items[new_key] = v
    return items
