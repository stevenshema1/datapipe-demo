"""Cleaning operations for DataTable objects.

Provides functions to drop rows with null values, fill missing values
using various strategies, remove duplicate rows, filter outliers,
coerce column data types, and strip whitespace from string columns.
"""

from __future__ import annotations

import statistics
from typing import Any, Callable

from pipeline.core.datatable import DataTable
from pipeline.core.types import DataType, coerce_value, infer_type


def drop_nulls(table: DataTable, columns: list[str] | None = None, how: str = "any") -> DataTable:
    """Remove rows containing null values from the table.

    Args:
        table: Input DataTable.
        columns: Subset of columns to check for nulls; defaults to all columns.
        how: ``"any"`` drops rows with at least one null; ``"all"`` drops rows
            where every selected column is null.

    Returns:
        A new DataTable with null rows removed.
    """
    cols = columns or table.columns
    result: dict[str, list[Any]] = {c: [] for c in table.columns}

    for row in table.iter_rows():
        nulls = [row[c] is None for c in cols]
        if how == "any" and any(nulls):
            continue
        if how == "all" and all(nulls):
            continue
        for c in table.columns:
            result[c].append(row[c])

    return DataTable(data=result)


def fill_nulls(
    table: DataTable,
    value: Any | None = None,
    strategy: str | None = None,
    columns: list[str] | None = None,
) -> DataTable:
    """Fill null values in specified columns using a constant or strategy.

    Supported strategies: ``"mean"``, ``"median"``, ``"mode"``, ``"ffill"``
    (forward fill), ``"bfill"`` (backward fill). If both *value* and
    *strategy* are provided, *value* takes precedence.

    Args:
        table: Input DataTable.
        value: Constant value to replace nulls.
        strategy: Imputation strategy name.
        columns: Columns to fill; defaults to all columns.

    Returns:
        A new DataTable with nulls filled.
    """
    cols = columns or table.columns
    result = table.copy()

    for col_name in cols:
        col_data = result.get_column(col_name)
        if value is not None:
            filled = [v if v is not None else value for v in col_data]
        elif strategy == "mean":
            numeric = [v for v in col_data if v is not None and isinstance(v, (int, float))]
            if numeric:
                mean_val = statistics.mean(numeric)
                filled = [v if v is not None else mean_val for v in col_data]
            else:
                filled = col_data
        elif strategy == "median":
            numeric = [v for v in col_data if v is not None and isinstance(v, (int, float))]
            if numeric:
                median_val = statistics.median(numeric)
                filled = [v if v is not None else median_val for v in col_data]
            else:
                filled = col_data
        elif strategy == "mode":
            non_null = [v for v in col_data if v is not None]
            if non_null:
                mode_val = statistics.mode(non_null)
                filled = [v if v is not None else mode_val for v in col_data]
            else:
                filled = col_data
        elif strategy == "ffill":
            filled = []
            last_valid = None
            for v in col_data:
                if v is not None:
                    last_valid = v
                filled.append(last_valid if v is None else v)
        elif strategy == "bfill":
            filled = []
            next_valid = None
            for v in reversed(col_data):
                if v is not None:
                    next_valid = v
                filled.insert(0, next_valid if v is None else v)
        else:
            filled = col_data

        result.set_column(col_name, filled)

    return result


def drop_duplicates(table: DataTable, columns: list[str] | None = None, keep: str = "first") -> DataTable:
    """Remove duplicate rows from the table.

    Args:
        table: Input DataTable.
        columns: Columns to consider when identifying duplicates;
            defaults to all columns.
        keep: Determines which duplicate to keep (currently only
            ``"first"`` is supported).

    Returns:
        A new DataTable with duplicates removed.
    """
    cols = columns or table.columns
    seen: set[tuple[Any, ...]] = set()
    result: dict[str, list[Any]] = {c: [] for c in table.columns}

    for row in table.iter_rows():
        key = tuple(row[c] for c in cols)
        if key in seen:
            continue
        seen.add(key)
        for c in table.columns:
            result[c].append(row[c])

    return DataTable(data=result)


def remove_outliers(table: DataTable, column: str, method: str = "iqr", factor: float = 1.5) -> DataTable:
    """Remove rows where the value in *column* is considered an outlier.

    Supports the IQR and z-score methods.

    Args:
        table: Input DataTable.
        column: Column to evaluate for outliers.
        method: ``"iqr"`` (interquartile range) or ``"zscore"``.
        factor: Multiplier for the IQR or standard deviation.

    Returns:
        A new DataTable with outlier rows removed.

    Raises:
        ValueError: If *method* is not recognised.
    """
    col_data = table.get_column(column)
    numeric = [v for v in col_data if v is not None and isinstance(v, (int, float))]
    if not numeric:
        return table.copy()

    if method == "iqr":
        sorted_vals = sorted(numeric)
        n = len(sorted_vals)
        q1 = sorted_vals[n // 4]
        q3 = sorted_vals[(3 * n) // 4]
        iqr = q3 - q1
        lower = q1 - factor * iqr
        upper = q3 + factor * iqr
    elif method == "zscore":
        mean = statistics.mean(numeric)
        stdev = statistics.stdev(numeric) if len(numeric) > 1 else 1.0
        lower = mean - factor * stdev
        upper = mean + factor * stdev
    else:
        raise ValueError(f"Unknown method: {method}")

    result: dict[str, list[Any]] = {c: [] for c in table.columns}
    for row in table.iter_rows():
        v = row[column]
        if v is not None and isinstance(v, (int, float)) and (v < lower or v > upper):
            continue
        for c in table.columns:
            result[c].append(row[c])

    return DataTable(data=result)


def coerce_types(table: DataTable, types: dict[str, DataType]) -> DataTable:
    """Coerce columns to the specified data types.

    Values that cannot be coerced are replaced with ``None``.

    Args:
        table: Input DataTable.
        types: Mapping of column names to target DataType values.

    Returns:
        A new DataTable with coerced column types.
    """
    result = table.copy()
    for col_name, target_type in types.items():
        col_data = result.get_column(col_name)
        coerced = []
        for v in col_data:
            try:
                coerced.append(coerce_value(v, target_type))
            except (ValueError, TypeError):
                coerced.append(None)
        result.set_column(col_name, coerced)
        for i, col in enumerate(result.schema.columns):
            if col.name == col_name:
                result.schema.columns[i] = col
                break
    return result


def strip_whitespace(table: DataTable, columns: list[str] | None = None) -> DataTable:
    """Strip leading and trailing whitespace from string columns.

    Non-string values are left unchanged.

    Args:
        table: Input DataTable.
        columns: Columns to strip; defaults to all columns.

    Returns:
        A new DataTable with whitespace stripped.
    """
    cols = columns or table.columns
    result = table.copy()
    for col_name in cols:
        col_data = result.get_column(col_name)
        stripped = []
        for v in col_data:
            if isinstance(v, str):
                stripped.append(v.strip())
            else:
                stripped.append(v)
        result.set_column(col_name, stripped)
    return result
