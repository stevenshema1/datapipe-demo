"""Advanced analytics: time-series, regression, clustering, and outlier detection.

Provides moving averages, linear regression and forecasting, k-means
clustering, IQR-based outlier detection, and z-score normalization.
"""

from __future__ import annotations

import math
import statistics
from typing import Any

from pipeline.core.datatable import DataTable


def simple_moving_average(values: list[float], window: int) -> list[float]:
    """Compute the simple moving average over a sliding window.

    The first ``window - 1`` positions are filled with ``NaN``.

    Args:
        values: Input time-series values.
        window: Number of points in the sliding window (>= 1).

    Returns:
        A list of the same length as *values* with SMA values.
    """
    if not values or window < 1:
        return []
    result: list[float] = []
    for i in range(len(values)):
        if i < window - 1:
            result.append(float("nan"))
        else:
            result.append(statistics.mean(values[i - window + 1 : i + 1]))
    return result


def exponential_moving_average(values: list[float], alpha: float = 0.3) -> list[float]:
    """Compute the exponential moving average with a smoothing factor.

    ``EMA[i] = alpha * values[i] + (1 - alpha) * EMA[i-1]``

    Args:
        values: Input time-series values.
        alpha: Smoothing factor between 0 and 1 (default 0.3).

    Returns:
        A list of the same length as *values* with EMA values.
    """
    if not values:
        return []
    result: list[float] = [values[0]]
    for i in range(1, len(values)):
        result.append(alpha * values[i] + (1 - alpha) * result[-1])
    return result


def linear_regression(x: list[float], y: list[float]) -> dict[str, float]:
    """Fit a simple linear regression ``y = slope * x + intercept``.

    Pairs containing ``None`` are excluded. Requires at least 2 valid pairs.

    Args:
        x: Independent variable values.
        y: Dependent variable values.

    Returns:
        A dict with keys ``slope``, ``intercept``, ``r_squared``, and ``n``
        (number of valid pairs used).
    """
    pairs = [(a, b) for a, b in zip(x, y) if a is not None and b is not None]
    if len(pairs) < 2:
        return {"slope": 0.0, "intercept": 0.0, "r_squared": 0.0, "n": len(pairs)}
    n = len(pairs)
    x_vals = [p[0] for p in pairs]
    y_vals = [p[1] for p in pairs]
    mean_x = statistics.mean(x_vals)
    mean_y = statistics.mean(y_vals)
    num = sum((xi - mean_x) * (yi - mean_y) for xi, yi in zip(x_vals, y_vals))
    denom = sum((xi - mean_x) ** 2 for xi in x_vals)
    slope = num / denom if denom != 0 else 0.0
    intercept = mean_y - slope * mean_x
    ss_res = sum((yi - (slope * xi + intercept)) ** 2 for xi, yi in zip(x_vals, y_vals))
    ss_tot = sum((yi - mean_y) ** 2 for yi in y_vals)
    r_squared = 1 - (ss_res / ss_tot) if ss_tot != 0 else 0.0
    return {"slope": slope, "intercept": intercept, "r_squared": r_squared, "n": n}


def forecast_linear(table: DataTable, x_col: str, y_col: str, steps: int = 5) -> DataTable:
    """Extend a linear trend with a given number of forecast steps.

    Fits a linear regression on ``(x_col, y_col)`` and appends *steps*
    predicted points beyond the maximum observed x value.

    Args:
        table: Source DataTable.
        x_col: Name of the independent-variable column.
        y_col: Name of the dependent-variable column.
        steps: Number of forecast points to generate.

    Returns:
        A DataTable with columns ``{x_col,y_col}_original`` and
        ``{x_col,y_col}_forecast``, where forecast positions have
        ``None`` in the original columns and vice-versa.
    """
    x = table.get_column(x_col)
    y = table.get_column(y_col)
    numeric_x = [v if isinstance(v, (int, float)) else 0.0 for v in x]
    numeric_y = [v if isinstance(v, (int, float)) else 0.0 for v in y]
    model = linear_regression(numeric_x, numeric_y)
    max_x = max(numeric_x) if numeric_x else 0
    forecast_x = [max_x + i + 1 for i in range(steps)]
    forecast_y = [model["slope"] * fx + model["intercept"] for fx in forecast_x]
    result_x = list(numeric_x) + forecast_x
    result_y = list(numeric_y) + forecast_y
    return DataTable(data={
        f"{x_col}_original": list(numeric_x) + [None] * steps,
        f"{y_col}_original": list(numeric_y) + [None] * steps,
        f"{x_col}_forecast": [None] * len(numeric_x) + forecast_x,
        f"{y_col}_forecast": [None] * len(numeric_y) + forecast_y,
    })


def kmeans_cluster(table: DataTable, columns: list[str], k: int = 3, max_iter: int = 100) -> DataTable:
    """Partition rows into *k* clusters using the k-means algorithm.

    Only rows with numeric values for all specified *columns* are
    clustered. Remaining rows are assigned to cluster 0.

    Args:
        table: Source DataTable.
        columns: Numeric column names used as feature dimensions.
        k: Number of clusters (default 3).
        max_iter: Maximum iterations for centroid refinement.

    Returns:
        A copy of the input DataTable with an added ``cluster`` column
        (integer labels 0 .. k-1).
    """
    points = []
    for row in table.iter_rows():
        vec = [row[c] for c in columns if isinstance(row[c], (int, float))]
        if len(vec) == len(columns):
            points.append(vec)
    if not points or len(points) < k:
        result = table.copy()
        result.add_column("cluster", [0] * table.nrows)
        return result
    centroids = points[:k]
    for _ in range(max_iter):
        clusters = [[] for _ in range(k)]
        for p in points:
            dists = [_euclidean(p, c) for c in centroids]
            cluster_idx = min(range(k), key=lambda i: dists[i])
            clusters[cluster_idx].append(p)
        new_centroids = []
        for c in clusters:
            if c:
                new_centroids.append([sum(dim) / len(c) for dim in zip(*c)])
            else:
                new_centroids.append(centroids[len(new_centroids)])
        if new_centroids == centroids:
            break
        centroids = new_centroids
    assignments: list[int] = []
    point_idx = 0
    for row in table.iter_rows():
        vec = [row[c] for c in columns if isinstance(row[c], (int, float))]
        if len(vec) == len(columns):
            dists = [_euclidean(vec, c) for c in centroids]
            assignments.append(min(range(k), key=lambda i: dists[i]))
        else:
            assignments.append(0)
        point_idx += 1
    result = table.copy()
    result.add_column("cluster", assignments)
    return result


def _euclidean(a: list[float], b: list[float]) -> float:
    return math.sqrt(sum((x - y) ** 2 for x, y in zip(a, b)))


def outlier_detection_iqr(table: DataTable, column: str, factor: float = 1.5) -> DataTable:
    """Flag outliers in a column using the IQR rule.

    Points below ``Q1 - factor * IQR`` or above ``Q3 + factor * IQR``
    are marked as outliers.

    Args:
        table: Source DataTable.
        column: Column name to evaluate.
        factor: IQR multiplier (default 1.5, use 3.0 for extreme outliers).

    Returns:
        A copy of the input DataTable with an added ``is_outlier``
        boolean column.
    """
    col_data = table.get_column(column)
    numeric = [v for v in col_data if v is not None and isinstance(v, (int, float))]
    if not numeric:
        result = table.copy()
        result.add_column("is_outlier", [False] * table.nrows)
        return result
    sorted_vals = sorted(numeric)
    n = len(sorted_vals)
    q1 = sorted_vals[n // 4]
    q3 = sorted_vals[(3 * n) // 4]
    iqr = q3 - q1
    lower = q1 - factor * iqr
    upper = q3 + factor * iqr
    is_outlier = []
    for v in col_data:
        if v is not None and isinstance(v, (int, float)):
            is_outlier.append(v < lower or v > upper)
        else:
            is_outlier.append(False)
    result = table.copy()
    result.add_column("is_outlier", is_outlier)
    return result


def zscore_normalize(table: DataTable, column: str) -> DataTable:
    """Compute z-score normalization for a numeric column.

    ``z = (x - mean) / std``. Non-numeric values are set to ``None``.
    If the column has fewer than 2 numeric values all z-scores are 0.0.

    Args:
        table: Source DataTable.
        column: Column name to normalize.

    Returns:
        A copy of the input DataTable with an added ``{column}_zscore``
        column.
    """
    col_data = table.get_column(column)
    numeric = [v for v in col_data if isinstance(v, (int, float))]
    if not numeric or len(numeric) < 2:
        result = table.copy()
        result.add_column(f"{column}_zscore", [0.0] * table.nrows)
        return result
    mean = statistics.mean(numeric)
    std = statistics.stdev(numeric)
    zscores = [(v - mean) / std if std > 0 else 0.0 if v is not None else None for v in col_data]
    result = table.copy()
    result.add_column(f"{column}_zscore", zscores)
    return result
