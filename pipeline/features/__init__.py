"""Feature engineering utilities for DataTable.

Provides functions to generate polynomial features, interaction terms,
date-based features, text length features, and bin counts.
"""

from __future__ import annotations

import datetime
import math
from typing import Any

from pipeline.core.datatable import DataTable


def polynomial_features(table: DataTable, columns: list[str], degree: int = 2) -> DataTable:
    """Generate polynomial feature columns up to a given degree.

    Args:
        table: The source DataTable.
        columns: Names of columns to expand.
        degree: Maximum polynomial degree (>= 2).

    Returns:
        A new DataTable with polynomial feature columns appended.
    """
    result = table.copy()
    for col in columns:
        col_data = result.get_column(col)
        numeric = [v if isinstance(v, (int, float)) else 0.0 for v in col_data]
        for d in range(2, degree + 1):
            new_col = f"{col}^{d}"
            result.add_column(new_col, [v ** d if v is not None else None for v in numeric])
    return result


def interaction_features(table: DataTable, col1: str, col2: str) -> DataTable:
    """Generate an interaction (product) feature from two columns.

    Args:
        table: The source DataTable.
        col1: Name of the first column.
        col2: Name of the second column.

    Returns:
        A new DataTable with the interaction column appended.
    """
    result = table.copy()
    c1 = result.get_column(col1)
    c2 = result.get_column(col2)
    n1 = [v if isinstance(v, (int, float)) else 0.0 for v in c1]
    n2 = [v if isinstance(v, (int, float)) else 0.0 for v in c2]
    new_col = f"{col1}_x_{col2}"
    result.add_column(new_col, [a * b if a is not None and b is not None else None for a, b in zip(n1, n2)])
    return result


def date_features(table: DataTable, column: str) -> DataTable:
    """Extract year, month, day, weekday, and quarter from a datetime column.

    Args:
        table: The source DataTable.
        column: Name of the datetime column.

    Returns:
        A new DataTable with date-based feature columns appended.
    """
    result = table.copy()
    col_data = result.get_column(column)
    years: list[Any] = []
    months: list[Any] = []
    days: list[Any] = []
    weekdays: list[Any] = []
    quarters: list[Any] = []
    for v in col_data:
        if isinstance(v, datetime.datetime):
            dt = v
        elif isinstance(v, datetime.date):
            dt = datetime.datetime.combine(v, datetime.datetime.min.time())
        elif isinstance(v, str):
            parsed = None
            for fmt in ("%Y-%m-%d", "%Y-%m-%dT%H:%M:%S", "%Y-%m-%d %H:%M:%S", "%Y/%m/%d", "%d-%m-%Y"):
                try:
                    parsed = datetime.datetime.strptime(v, fmt)
                    break
                except ValueError:
                    pass
            dt = parsed
        else:
            dt = None
        if dt is not None:
            years.append(dt.year)
            months.append(dt.month)
            days.append(dt.day)
            weekdays.append(dt.weekday())
            quarters.append((dt.month - 1) // 3 + 1)
        else:
            years.append(None)
            months.append(None)
            days.append(None)
            weekdays.append(None)
            quarters.append(None)
    result.add_column(f"{column}_year", years)
    result.add_column(f"{column}_month", months)
    result.add_column(f"{column}_day", days)
    result.add_column(f"{column}_weekday", weekdays)
    result.add_column(f"{column}_quarter", quarters)
    return result


def text_length_features(table: DataTable, column: str) -> DataTable:
    """Compute character length and word count from a text column.

    Args:
        table: The source DataTable.
        column: Name of the text column.

    Returns:
        A new DataTable with length and word-count columns appended.
    """
    result = table.copy()
    col_data = result.get_column(column)
    lengths: list[int] = []
    word_counts: list[int] = []
    for v in col_data:
        if isinstance(v, str):
            lengths.append(len(v))
            word_counts.append(len(v.split()))
        else:
            lengths.append(0)
            word_counts.append(0)
    result.add_column(f"{column}_length", lengths)
    result.add_column(f"{column}_word_count", word_counts)
    return result


def bin_counts(table: DataTable, column: str, bins: int | list[float] = 10) -> dict[str, int]:
    """Compute histogram bin counts for a numeric column.

    Args:
        table: The source DataTable.
        column: Name of the numeric column.
        bins: Number of equal-width bins, or a list of bin edges.

    Returns:
        Dictionary mapping bin labels to their counts.
    """
    col_data = table.get_column(column)
    numeric = [v for v in col_data if v is not None and isinstance(v, (int, float))]
    if not numeric:
        return {}
    if isinstance(bins, int):
        min_v = min(numeric)
        max_v = max(numeric)
        if min_v == max_v:
            return {str(min_v): len(numeric)}
        bin_edges = [min_v + (max_v - min_v) * i / bins for i in range(bins + 1)]
    else:
        bin_edges = sorted(bins)
    counts: dict[str, int] = {}
    for i in range(len(bin_edges) - 1):
        label = f"[{bin_edges[i]}, {bin_edges[i+1]})" if i < len(bin_edges) - 2 else f"[{bin_edges[i]}, {bin_edges[i+1]}]"
        counts[label] = 0
    for v in numeric:
        for i in range(len(bin_edges) - 1):
            if i == len(bin_edges) - 2:
                if bin_edges[i] <= v <= bin_edges[i + 1]:
                    label = f"[{bin_edges[i]}, {bin_edges[i+1]}]"
                    counts[label] = counts.get(label, 0) + 1
                    break
            elif bin_edges[i] <= v < bin_edges[i + 1]:
                label = f"[{bin_edges[i]}, {bin_edges[i+1]})"
                counts[label] = counts.get(label, 0) + 1
                break
    return counts
