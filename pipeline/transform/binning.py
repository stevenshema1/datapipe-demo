"""Binning (discretisation) transform operations for DataTable.

Provides equal-width binning, quantile-based binning, and
custom edge-based binning for numeric columns.
"""

from __future__ import annotations

import statistics
from typing import Any

from pipeline.core.datatable import DataTable


def _get_numeric(table: DataTable, col_name: str) -> list[tuple[int, float]]:
    col_data = table.get_column(col_name)
    return [(i, v) for i, v in enumerate(col_data) if v is not None and isinstance(v, (int, float))]


def bin_column(table: DataTable, column: str, bins: int = 4, labels: list[str] | None = None) -> DataTable:
    """Discretise a numeric column into equal-width bins.

    The result is stored in a new column named ``{column}_binned``.

    Args:
        table: Input DataTable.
        column: Name of the column to bin.
        bins: Number of equal-width bins.
        labels: Optional list of label strings, one per bin.

    Returns:
        A new DataTable with the binned column appended.

    Raises:
        ValueError: If *labels* length does not match *bins*.
    """
    result = table.copy()
    numeric = _get_numeric(result, column)
    if not numeric:
        return result

    values = [v for _, v in numeric]
    min_v = min(values)
    max_v = max(values)
    bin_width = (max_v - min_v) / bins
    if bin_width == 0:
        return result

    if labels and len(labels) != bins:
        raise ValueError(f"Expected {bins} labels, got {len(labels)}")

    new_col = list(result.get_column(column))
    for i, v in numeric:
        idx = min(int((v - min_v) / bin_width), bins - 1)
        new_col[i] = labels[idx] if labels else f"bin_{idx}"

    result.set_column(f"{column}_binned", new_col)
    return result


def quantile_bin(table: DataTable, column: str, q: int = 4, labels: list[str] | None = None) -> DataTable:
    """Discretise a numeric column into quantile-based bins.

    Each bin contains approximately the same number of observations.
    The result is stored in a new column named ``{column}_quantiled``.

    Args:
        table: Input DataTable.
        column: Name of the column to bin.
        q: Number of quantile bins.
        labels: Optional list of label strings, one per bin.

    Returns:
        A new DataTable with the quantile-binned column appended.

    Raises:
        ValueError: If *labels* length does not match *q*.
    """
    result = table.copy()
    numeric = _get_numeric(result, column)
    if len(numeric) < q:
        return result

    values = sorted([v for _, v in numeric])
    n = len(values)
    bin_edges = [values[int(i * n / q)] for i in range(q)]
    bin_edges.append(values[-1])

    if labels and len(labels) != q:
        raise ValueError(f"Expected {q} labels, got {len(labels)}")

    new_col = list(result.get_column(column))
    for i, v in _get_numeric(result, column):
        idx = q - 1
        for j in range(q):
            if v <= bin_edges[j + 1]:
                idx = j
                break
        new_col[i] = labels[idx] if labels else f"q{idx}"

    result.set_column(f"{column}_quantiled", new_col)
    return result


def custom_bin(table: DataTable, column: str, edges: list[float], labels: list[str] | None = None) -> DataTable:
    """Discretise a numeric column using user-defined bin edges.

    Values outside the edge range are labelled ``"outside"``.
    The result is stored in a new column named ``{column}_custom_binned``.

    Args:
        table: Input DataTable.
        column: Name of the column to bin.
        edges: Sorted list of bin boundaries.
        labels: Optional list of label strings, one per bin (i.e.
            ``len(edges) - 1`` labels).

    Returns:
        A new DataTable with the custom-binned column appended.

    Raises:
        ValueError: If *labels* length does not match ``len(edges) - 1``.
    """
    result = table.copy()
    if labels and len(labels) != len(edges) - 1:
        raise ValueError(f"Expected {len(edges) - 1} labels, got {len(labels)}")

    new_col = list(result.get_column(column))
    for i, v in _get_numeric(result, column):
        idx = -1
        for j in range(len(edges) - 1):
            if edges[j] <= v < edges[j + 1]:
                idx = j
                break
        if idx >= 0:
            new_col[i] = labels[idx] if labels else f"range_{idx}"
        else:
            new_col[i] = "outside"

    result.set_column(f"{column}_custom_binned", new_col)
    return result
