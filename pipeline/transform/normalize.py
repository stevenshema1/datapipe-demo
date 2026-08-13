"""Normalisation and scaling transforms for DataTable.

Provides min-max normalisation, z-score standardisation, and
range scaling for numeric columns.
"""

from __future__ import annotations

import statistics
from typing import Any

from pipeline.core.datatable import DataTable


def normalize_minmax(table: DataTable, columns: list[str] | None = None) -> DataTable:
    """Apply min-max normalisation to scale values to [0, 1].

    Each value is transformed as ``(x - min) / (max - min)``.

    Args:
        table: Input DataTable.
        columns: Columns to normalise; defaults to all columns.

    Returns:
        A new DataTable with min-max normalised columns.
    """
    cols = columns or table.columns
    result = table.copy()

    for col_name in cols:
        col_data = result.get_column(col_name)
        numeric = [(i, v) for i, v in enumerate(col_data) if v is not None and isinstance(v, (int, float))]
        if not numeric:
            continue
        values = [v for _, v in numeric]
        min_v = min(values)
        max_v = max(values)
        if max_v == min_v:
            continue
        new_data = list(col_data)
        for i, v in numeric:
            new_data[i] = (v - min_v) / (max_v - min_v)
        result.set_column(col_name, new_data)

    return result


def normalize_zscore(table: DataTable, columns: list[str] | None = None) -> DataTable:
    """Apply z-score normalisation (standardisation).

    Each value is transformed as ``(x - mean) / stddev``, resulting
    in a distribution with mean 0 and standard deviation 1.

    Args:
        table: Input DataTable.
        columns: Columns to normalise; defaults to all columns.

    Returns:
        A new DataTable with z-score normalised columns.
    """
    cols = columns or table.columns
    result = table.copy()

    for col_name in cols:
        col_data = result.get_column(col_name)
        numeric = [(i, v) for i, v in enumerate(col_data) if v is not None and isinstance(v, (int, float))]
        if len(numeric) < 2:
            continue
        values = [v for _, v in numeric]
        mean = statistics.mean(values)
        stdev = statistics.stdev(values)
        if stdev == 0:
            continue
        new_data = list(col_data)
        for i, v in numeric:
            new_data[i] = (v - mean) / stdev
        result.set_column(col_name, new_data)

    return result


def scale_range(table: DataTable, columns: list[str] | None = None, lower: float = 0.0, upper: float = 1.0) -> DataTable:
    """Scale numeric columns to an arbitrary [lower, upper] range.

    Internally applies min-max normalisation first, then rescales
    to the requested range.

    Args:
        table: Input DataTable.
        columns: Columns to scale; defaults to all columns.
        lower: Lower bound of the target range.
        upper: Upper bound of the target range.

    Returns:
        A new DataTable with range-scaled columns.
    """
    result = normalize_minmax(table, columns)
    if lower == 0.0 and upper == 1.0:
        return result

    for col_name in (columns or table.columns):
        col_data = result.get_column(col_name)
        new_data = []
        for v in col_data:
            if v is not None and isinstance(v, (int, float)):
                new_data.append(v * (upper - lower) + lower)
            else:
                new_data.append(v)
        result.set_column(col_name, new_data)

    return result
