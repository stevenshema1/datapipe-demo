"""Time-series operations: rolling windows, lags, diffs, cumulative sums, and resampling.

Provides functions for common time-series calculations on DataTable columns.
"""

from __future__ import annotations

import statistics
from typing import Any, Callable

from pipeline.core.datatable import DataTable


def rolling_mean(table: DataTable, column: str, window: int, min_periods: int | None = None) -> list[float]:
    """Compute the rolling mean over a fixed window.

    Args:
        table: The source DataTable.
        column: Name of the numeric column.
        window: Window size (number of periods).
        min_periods: Minimum number of non-null values required. Defaults to window.

    Returns:
        List of rolling mean values; leading positions are NaN.
    """
    col_data = table.get_column(column)
    numeric = [v if isinstance(v, (int, float)) else 0.0 for v in col_data]
    min_periods = min_periods or window
    result: list[float] = []
    for i in range(len(numeric)):
        if i < window - 1:
            result.append(float("nan"))
        else:
            window_vals = numeric[i - window + 1 : i + 1]
            non_null = [v for v in window_vals if v is not None]
            if len(non_null) >= min_periods:
                result.append(statistics.mean(non_null))
            else:
                result.append(float("nan"))
    return result


def rolling_sum(table: DataTable, column: str, window: int, min_periods: int | None = None) -> list[float]:
    """Compute the rolling sum over a fixed window.

    Args:
        table: The source DataTable.
        column: Name of the numeric column.
        window: Window size (number of periods).
        min_periods: Minimum number of non-null values required. Defaults to window.

    Returns:
        List of rolling sum values; leading positions are NaN.
    """
    col_data = table.get_column(column)
    numeric = [v if isinstance(v, (int, float)) else 0.0 for v in col_data]
    min_periods = min_periods or window
    result: list[float] = []
    for i in range(len(numeric)):
        if i < window - 1:
            result.append(float("nan"))
        else:
            window_vals = numeric[i - window + 1 : i + 1]
            non_null = [v for v in window_vals if v is not None]
            if len(non_null) >= min_periods:
                result.append(sum(non_null))
            else:
                result.append(float("nan"))
    return result


def rolling_std(table: DataTable, column: str, window: int, min_periods: int | None = None) -> list[float]:
    """Compute the rolling standard deviation over a fixed window.

    Args:
        table: The source DataTable.
        column: Name of the numeric column.
        window: Window size (number of periods).
        min_periods: Minimum number of non-null values required. Defaults to window.

    Returns:
        List of rolling standard deviation values; leading positions are NaN.
    """
    col_data = table.get_column(column)
    numeric = [v if isinstance(v, (int, float)) else 0.0 for v in col_data]
    min_periods = min_periods or window
    result: list[float] = []
    for i in range(len(numeric)):
        if i < window - 1:
            result.append(float("nan"))
        else:
            window_vals = numeric[i - window + 1 : i + 1]
            non_null = [v for v in window_vals if v is not None]
            if len(non_null) >= min_periods and len(non_null) > 1:
                result.append(statistics.stdev(non_null))
            else:
                result.append(float("nan"))
    return result


def lag_column(table: DataTable, column: str, periods: int = 1, fill_value: Any = None) -> list[Any]:
    """Shift column values forward by a given number of periods.

    Args:
        table: The source DataTable.
        column: Name of the column to lag.
        periods: Number of periods to shift.
        fill_value: Value to insert for the leading positions.

    Returns:
        List of lagged values.
    """
    col_data = table.get_column(column)
    return [fill_value] * periods + list(col_data[:-periods])


def diff_column(table: DataTable, column: str, periods: int = 1) -> list[Any]:
    """Compute the difference between consecutive (or period-spaced) values.

    Args:
        table: The source DataTable.
        column: Name of the numeric column.
        periods: Spacing between compared values.

    Returns:
        List of differenced values; leading positions are None.
    """
    col_data = table.get_column(column)
    numeric = [v if isinstance(v, (int, float)) else 0.0 for v in col_data]
    result: list[Any] = [None] * periods
    for i in range(periods, len(numeric)):
        if numeric[i] is not None and numeric[i - periods] is not None:
            result.append(numeric[i] - numeric[i - periods])
        else:
            result.append(None)
    return result


def cumsum_column(table: DataTable, column: str) -> list[float]:
    """Compute the cumulative sum of a column.

    Args:
        table: The source DataTable.
        column: Name of the numeric column.

    Returns:
        List of cumulative sum values.
    """
    col_data = table.get_column(column)
    numeric = [v if isinstance(v, (int, float)) else 0.0 for v in col_data]
    result: list[float] = []
    acc = 0.0
    for v in numeric:
        if v is not None:
            acc += v
        result.append(acc)
    return result


def resample_time(
    table: DataTable,
    time_column: str,
    value_column: str,
    freq: str = "D",
    agg: str = "mean",
) -> DataTable:
    """Resample a time-series column at a given frequency with an aggregation.

    Supports frequencies: D (day), H (hour), W (week), M (month), Y (year).

    Args:
        table: The source DataTable.
        time_column: Name of the datetime column.
        value_column: Name of the numeric value column.
        freq: Target frequency string (D, H, W, M, Y).
        agg: Aggregation function: mean, sum, min, max, median, std, count.

    Returns:
        A new DataTable with resampled time and aggregated value columns.
    """
    col_data = table.get_column(time_column)
    val_data = table.get_column(value_column)
    import datetime

    timestamps: list[datetime.datetime] = []
    for v in col_data:
        if isinstance(v, str):
            for fmt in ("%Y-%m-%d", "%Y-%m-%dT%H:%M:%S", "%Y-%m-%d %H:%M:%S"):
                try:
                    timestamps.append(datetime.datetime.strptime(v, fmt))
                    break
                except ValueError:
                    pass
        elif isinstance(v, datetime.datetime):
            timestamps.append(v)
        elif isinstance(v, datetime.date):
            timestamps.append(datetime.datetime.combine(v, datetime.datetime.min.time()))
        else:
            timestamps.append(None)

    freq_map = {"D": "day", "H": "hour", "W": "week", "M": "month", "Y": "year"}
    freq_key = freq_map.get(freq, "day")

    groups: dict[str, list[float]] = {}
    for ts, val in zip(timestamps, val_data):
        if ts is None or val is None:
            continue
        if freq_key == "day":
            key = ts.strftime("%Y-%m-%d")
        elif freq_key == "hour":
            key = ts.strftime("%Y-%m-%d %H:00")
        elif freq_key == "week":
            key = ts.strftime("%Y-W%W")
        elif freq_key == "month":
            key = ts.strftime("%Y-%m")
        elif freq_key == "year":
            key = ts.strftime("%Y")
        else:
            key = ts.strftime("%Y-%m-%d")
        groups.setdefault(key, []).append(val if isinstance(val, (int, float)) else 0.0)

    agg_map: dict[str, Callable[[list[float]], float]] = {
        "mean": statistics.mean,
        "sum": sum,
        "min": min,
        "max": max,
        "median": statistics.median,
        "std": lambda x: statistics.stdev(x) if len(x) > 1 else 0.0,
        "count": len,
    }
    agg_func = agg_map.get(agg, statistics.mean)

    keys_sorted = sorted(groups.keys())
    result_time: list[str] = []
    result_val: list[float] = []
    for k in keys_sorted:
        result_time.append(k)
        result_val.append(agg_func(groups[k]))

    return DataTable(data={time_column: result_time, f"{value_column}_{agg}": result_val})
