"""Grouping, aggregation, summarization, and pivoting for DataTable.

Provides high-level analytic operations: ``group_by``, ``aggregate``,
``summarize`` (column-wise statistics), and ``pivot_table``.
"""

from __future__ import annotations

import statistics
from collections import defaultdict
from typing import Any, Callable, Literal

from pipeline.core.datatable import DataTable

AggFunc = Callable[[list[Any]], Any] | Literal["sum", "mean", "median", "min", "max", "count", "std", "first", "last"]


def group_by(table: DataTable, keys: list[str]) -> list[tuple[tuple[Any, ...], DataTable]]:
    """Group a DataTable by one or more key columns.

    Each unique combination of key values becomes a group containing a
    sub-DataTable with the matching rows.

    Args:
        table: The DataTable to group.
        keys: Column names to group by.

    Returns:
        A list of ``(key_tuple, group_table)`` pairs.
    """
    groups: dict[tuple[Any, ...], list[int]] = defaultdict(list)
    for i, row in enumerate(table.iter_rows()):
        key = tuple(row[k] for k in keys)
        groups[key].append(i)

    result = []
    for key, indices in groups.items():
        group_data: dict[str, list[Any]] = {c: [] for c in table.columns}
        for idx in indices:
            for c in table.columns:
                group_data[c].append(table.get_column(c)[idx])
        result.append((key, DataTable(data=group_data)))

    return result


def aggregate(
    table: DataTable,
    keys: list[str],
    aggregations: dict[str, AggFunc],
) -> DataTable:
    """Group a DataTable and apply aggregation functions per group.

    The *aggregations* dict maps output column names to aggregation
    functions. Column names are expected to follow the pattern
    ``<func>_<col>`` (e.g. ``sum_revenue``) to identify the source column.

    Args:
        table: The DataTable to aggregate.
        keys: Column names to group by.
        aggregations: Mapping of output column name to aggregation
            spec (built-in name string or callable).

    Returns:
        A new DataTable with one row per group containing the key
        values and aggregated results.
    """
    groups = group_by(table, keys)
    result_data: dict[str, list[Any]] = {k: [] for k in keys}
    for agg_name in aggregations:
        result_data[agg_name] = []

    for key, group in groups:
        for i, k in enumerate(keys):
            result_data[k].append(key[i])
        for agg_name, func in aggregations.items():
            col_name = agg_name.split("_", 1)[-1] if "_" in agg_name else ""
            values = group.get_column(col_name) if col_name else []
            result_data[agg_name].append(_apply_agg(values, func))

    return DataTable(data=result_data)


def summarize(table: DataTable) -> DataTable:
    """Compute descriptive statistics for every column in a DataTable.

    For numeric columns the output includes mean, median, min, max, and
    standard deviation. All columns include count, null count, and unique
    count.

    Args:
        table: The DataTable to summarize.

    Returns:
        A DataTable with one row per input column and columns:
        ``column``, ``dtype``, ``count``, ``null_count``, ``unique``,
        ``mean``, ``median``, ``min``, ``max``, ``std``.
    """
    rows = []
    for col in table.columns:
        values = table.get_column(col)
        numeric = [v for v in values if v is not None and isinstance(v, (int, float))]
        non_null = [v for v in values if v is not None]
        row = {
            "column": col,
            "dtype": next((c.dtype.value for c in table.schema.columns if c.name == col), "unknown"),
            "count": len(values),
            "null_count": values.count(None),
            "unique": len(set(non_null)),
        }
        if numeric:
            row["mean"] = statistics.mean(numeric)
            row["median"] = statistics.median(numeric)
            row["min"] = min(numeric)
            row["max"] = max(numeric)
            row["std"] = statistics.stdev(numeric) if len(numeric) > 1 else 0.0
        else:
            row["mean"] = None
            row["median"] = None
            row["min"] = None
            row["max"] = None
            row["std"] = None
        rows.append(row)

    return DataTable(data={k: [r[k] for r in rows] for k in rows[0].keys()})


def pivot_table(
    table: DataTable,
    index: str,
    columns: str,
    values: str,
    aggfunc: AggFunc = "sum",
) -> DataTable:
    """Create a pivot table from a DataTable.

    Rows are unique values from *index*, columns are unique values from
    *columns*, and cells are the *values* aggregated with *aggfunc*.

    Args:
        table: The DataTable to pivot.
        index: Column whose unique values become rows.
        columns: Column whose unique values become column headers.
        values: Column whose values are aggregated into cells.
        aggfunc: Aggregation function name or callable (default ``"sum"``).

    Returns:
        A new DataTable with the pivoted shape.
    """
    index_vals = table.get_column(index)
    col_vals = table.get_column(columns)
    val_vals = table.get_column(values)

    unique_indices = sorted(set(v for v in index_vals if v is not None), key=lambda x: str(x))
    unique_cols = sorted(set(v for v in col_vals if v is not None), key=lambda x: str(x))

    pivot: dict[Any, dict[Any, list[Any]]] = {ix: {cx: [] for cx in unique_cols} for ix in unique_indices}

    for i in range(table.nrows):
        ix = index_vals[i]
        cx = col_vals[i]
        v = val_vals[i]
        if ix is not None and cx is not None:
            pivot[ix][cx].append(v)

    result: dict[str, list[Any]] = {index: list(unique_indices)}
    for cx in unique_cols:
        result[str(cx)] = []
        for ix in unique_indices:
            result[str(cx)].append(_apply_agg(pivot[ix][cx], aggfunc))

    return DataTable(data=result)


def _apply_agg(values: list[Any], func: AggFunc) -> Any:
    if not values:
        return None
    numeric = [v for v in values if isinstance(v, (int, float))]
    if isinstance(func, str):
        if func == "sum":
            return sum(numeric) if numeric else 0
        elif func == "mean":
            return statistics.mean(numeric) if numeric else None
        elif func == "median":
            return statistics.median(numeric) if numeric else None
        elif func == "min":
            return min(numeric) if numeric else None
        elif func == "max":
            return max(numeric) if numeric else None
        elif func == "count":
            return len(values)
        elif func == "std":
            return statistics.stdev(numeric) if len(numeric) > 1 else 0.0
        elif func == "first":
            return values[0] if values else None
        elif func == "last":
            return values[-1] if values else None
    return func(values)
