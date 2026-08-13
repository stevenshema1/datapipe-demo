"""Statistical profiling functions for DataTable columns.

Provides moment-based statistics (skewness, kurtosis), frequency
tables, quantile computation, and a full dataset profile summary.
"""

from __future__ import annotations

import math
import statistics
from collections import Counter
from typing import Any

from pipeline.core.datatable import DataTable


def compute_skewness(values: list[float]) -> float:
    """Compute the sample skewness of a list of numeric values.

    Skewness measures asymmetry of the distribution.  Returns 0.0
    when there are fewer than 3 values or the standard deviation is
    zero.

    Args:
        values: Numeric values to compute skewness for.

    Returns:
        The skewness coefficient.
    """
    n = len(values)
    if n < 3:
        return 0.0
    mean = statistics.mean(values)
    stdev = statistics.stdev(values)
    if stdev == 0:
        return 0.0
    skew = sum((v - mean) ** 3 for v in values) / n
    return skew / (stdev ** 3)


def compute_kurtosis(values: list[float]) -> float:
    """Compute the excess kurtosis of a list of numeric values.

    Excess kurtosis is normalised so that a normal distribution has
    kurtosis 0.  Returns 0.0 when there are fewer than 4 values or
    the standard deviation is zero.

    Args:
        values: Numeric values to compute kurtosis for.

    Returns:
        The excess kurtosis coefficient.
    """
    n = len(values)
    if n < 4:
        return 0.0
    mean = statistics.mean(values)
    stdev = statistics.stdev(values)
    if stdev == 0:
        return 0.0
    kurt = sum((v - mean) ** 4 for v in values) / n
    return kurt / (stdev ** 4) - 3.0


def frequency_table(table: DataTable, column: str, max_buckets: int = 20) -> dict[str, Any]:
    """Build a frequency table for a column's non-null values.

    Args:
        table: The DataTable containing the column.
        column: Name of the column to analyse.
        max_buckets: Maximum number of top-value buckets to return.
            Defaults to 20.

    Returns:
        A dict with keys ``column``, ``total``, ``null_count``,
        ``unique_count``, and ``frequencies`` (a dict mapping each
        value to its count and percentage).
    """
    col_data = table.get_column(column)
    non_null = [v for v in col_data if v is not None]
    counter: Counter = Counter(str(v) for v in non_null)
    most_common = counter.most_common(max_buckets)
    total = len(non_null)
    return {
        "column": column,
        "total": total,
        "null_count": col_data.count(None),
        "unique_count": len(counter),
        "frequencies": {k: {"count": v, "pct": round(v / total * 100, 2) if total else 0} for k, v in most_common},
    }


def compute_quantiles(values: list[float], probs: list[float] | None = None) -> dict[float, float]:
    """Compute quantiles for a sorted list of numeric values.

    Args:
        values: Numeric values to compute quantiles for.
        probs: Probabilities (in [0, 1]) at which to compute
            quantiles.  Defaults to ``[0.0, 0.25, 0.5, 0.75, 1.0]``.

    Returns:
        A dict mapping each probability to the corresponding value
        at the nearest rank.
    """
    if probs is None:
        probs = [0.0, 0.25, 0.5, 0.75, 1.0]
    sorted_vals = sorted(values)
    n = len(sorted_vals)
    result: dict[float, float] = {}
    for p in probs:
        idx = int(p * (n - 1))
        result[p] = sorted_vals[idx]
    return result


def profile_dataset(table: DataTable) -> DataTable:
    """Generate a profiling summary for every column in a table.

    For numeric columns the profile includes min, max, mean, median,
    standard deviation, skewness, kurtosis, and quartiles (Q1, Q3).
    Non-numeric columns receive ``None`` for those metrics.

    Args:
        table: The DataTable to profile.

    Returns:
        A new DataTable with one row per input column and profiling
        statistics as columns.
    """
    rows = []
    for col in table.columns:
        values = table.get_column(col)
        numeric = [v for v in values if v is not None and isinstance(v, (int, float))]
        non_null = [v for v in values if v is not None]
        row: dict[str, Any] = {
            "column": col,
            "count": len(values),
            "nulls": values.count(None),
            "null_pct": round(values.count(None) / len(values) * 100, 2) if values else 0,
            "unique": len(set(non_null)),
            "dtype": str(type(non_null[0]).__name__) if non_null else "unknown",
        }
        if numeric:
            row["min"] = min(numeric)
            row["max"] = max(numeric)
            row["mean"] = round(statistics.mean(numeric), 4)
            row["median"] = statistics.median(numeric)
            row["stdev"] = round(statistics.stdev(numeric), 4) if len(numeric) > 1 else 0.0
            row["skewness"] = round(compute_skewness(numeric), 4) if len(numeric) >= 3 else 0.0
            row["kurtosis"] = round(compute_kurtosis(numeric), 4) if len(numeric) >= 4 else 0.0
            quantiles = compute_quantiles(numeric)
            row["q1"] = quantiles[0.25]
            row["q3"] = quantiles[0.75]
        else:
            for k in ("min", "max", "mean", "median", "stdev", "skewness", "kurtosis", "q1", "q3"):
                row[k] = None
        rows.append(row)

    return DataTable(data={k: [r[k] for r in rows] for k in rows[0].keys()})
