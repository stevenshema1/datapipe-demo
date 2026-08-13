"""Statistical analysis functions for DataTable and raw numeric lists.

Provides correlation coefficients, covariance, t-tests, and descriptive
statistics for exploring data distributions.
"""

from __future__ import annotations

import math
import statistics
from typing import Any

from pipeline.core.datatable import DataTable


def pearson_correlation(x: list[float], y: list[float]) -> float:
    """Compute the Pearson correlation coefficient between two lists.

    Pairs containing None are excluded pairwise.

    Args:
        x: First numeric list.
        y: Second numeric list.

    Returns:
        Pearson r value, or 0.0 if insufficient data.
    """
    if len(x) != len(y) or len(x) < 2:
        return 0.0
    pairs = [(a, b) for a, b in zip(x, y) if a is not None and b is not None]
    if len(pairs) < 2:
        return 0.0
    n = len(pairs)
    x_vals = [p[0] for p in pairs]
    y_vals = [p[1] for p in pairs]
    mean_x = statistics.mean(x_vals)
    mean_y = statistics.mean(y_vals)
    num = sum((xi - mean_x) * (yi - mean_y) for xi, yi in pairs)
    denom = math.sqrt(sum((xi - mean_x) ** 2 for xi in x_vals)) * math.sqrt(
        sum((yi - mean_y) ** 2 for yi in y_vals)
    )
    if denom == 0:
        return 0.0
    return num / denom


def spearman_correlation(x: list[float], y: list[float]) -> float:
    """Compute the Spearman rank correlation coefficient.

    Pairs containing None are excluded pairwise.

    Args:
        x: First numeric list.
        y: Second numeric list.

    Returns:
        Spearman rho value, or 0.0 if insufficient data.
    """
    pairs = [(a, b) for a, b in zip(x, y) if a is not None and b is not None]
    if len(pairs) < 3:
        return 0.0
    x_vals = [p[0] for p in pairs]
    y_vals = [p[1] for p in pairs]

    def rank(values: list[float]) -> list[float]:
        sorted_vals = sorted(values)
        rank_map = {v: i + 1 for i, v in enumerate(sorted_vals)}
        return [float(rank_map[v]) for v in values]

    x_ranked = rank(x_vals)
    y_ranked = rank(y_vals)
    return pearson_correlation(x_ranked, y_ranked)


def correlation_matrix(table: DataTable) -> dict[str, dict[str, float]]:
    """Compute a Pearson correlation matrix for all numeric columns.

    Args:
        table: The source DataTable.

    Returns:
        Nested dictionary mapping column pair -> Pearson r.
    """
    numeric_cols = []
    for col in table.columns:
        col_data = table.get_column(col)
        if any(isinstance(v, (int, float)) for v in col_data if v is not None):
            numeric_cols.append(col)
    matrix: dict[str, dict[str, float]] = {c: {} for c in numeric_cols}
    for i, c1 in enumerate(numeric_cols):
        for c2 in numeric_cols[i:]:
            vals1 = [v if isinstance(v, (int, float)) else 0.0 for v in table.get_column(c1)]
            vals2 = [v if isinstance(v, (int, float)) else 0.0 for v in table.get_column(c2)]
            corr = pearson_correlation(vals1, vals2)
            matrix[c1][c2] = corr
            matrix[c2][c1] = corr
    return matrix


def covariance(x: list[float], y: list[float]) -> float:
    """Compute the sample covariance between two lists.

    Pairs containing None are excluded pairwise.

    Args:
        x: First numeric list.
        y: Second numeric list.

    Returns:
        Sample covariance, or 0.0 if insufficient data.
    """
    pairs = [(a, b) for a, b in zip(x, y) if a is not None and b is not None]
    if len(pairs) < 2:
        return 0.0
    n = len(pairs)
    x_vals = [p[0] for p in pairs]
    y_vals = [p[1] for p in pairs]
    mean_x = statistics.mean(x_vals)
    mean_y = statistics.mean(y_vals)
    return sum((xi - mean_x) * (yi - mean_y) for xi, yi in pairs) / (n - 1)


def t_test_independent(
    group1: list[float],
    group2: list[float],
    equal_var: bool = True,
) -> dict[str, float]:
    """Perform an independent two-sample t-test.

    Uses Welch's t-test when equal_var is False.

    Args:
        group1: First group of numeric values.
        group2: Second group of numeric values.
        equal_var: Assume equal variance (pooled) when True.

    Returns:
        Dictionary with keys: t_statistic, p_value, degrees_of_freedom.
    """
    n1, n2 = len(group1), len(group2)
    if n1 < 2 or n2 < 2:
        return {"t_statistic": 0.0, "p_value": 1.0, "degrees_of_freedom": 0}
    mean1, mean2 = statistics.mean(group1), statistics.mean(group2)
    var1, var2 = statistics.variance(group1), statistics.variance(group2)
    if equal_var:
        pooled_var = ((n1 - 1) * var1 + (n2 - 1) * var2) / (n1 + n2 - 2)
        se = math.sqrt(pooled_var * (1 / n1 + 1 / n2))
        df = n1 + n2 - 2
    else:
        se = math.sqrt(var1 / n1 + var2 / n2)
        num = (var1 / n1 + var2 / n2) ** 2
        denom = (var1 / n1) ** 2 / (n1 - 1) + (var2 / n2) ** 2 / (n2 - 1)
        df = num / denom if denom > 0 else 0
    t_stat = (mean1 - mean2) / se if se != 0 else 0.0
    import warnings

    try:
        from scipy.stats import t as t_dist
        p_value = 2 * (1 - t_dist.cdf(abs(t_stat), df))
    except ImportError:
        p_value = float("nan")
    return {"t_statistic": t_stat, "p_value": p_value, "degrees_of_freedom": df}


def describe_numeric(table: DataTable, column: str) -> dict[str, float]:
    """Compute descriptive statistics for a numeric column.

    Includes count, mean, std, min, quartiles, median, max, skewness,
    and kurtosis.

    Args:
        table: The source DataTable.
        column: Name of the numeric column.

    Returns:
        Dictionary of summary statistics, or {} if the column is empty.
    """
    col_data = table.get_column(column)
    numeric = [v for v in col_data if v is not None and isinstance(v, (int, float))]
    if not numeric:
        return {}
    sorted_vals = sorted(numeric)
    n = len(numeric)
    return {
        "count": n,
        "mean": statistics.mean(numeric),
        "std": statistics.stdev(numeric) if n > 1 else 0.0,
        "min": min(numeric),
        "q1": sorted_vals[n // 4],
        "median": statistics.median(numeric),
        "q3": sorted_vals[(3 * n) // 4],
        "max": max(numeric),
        "skewness": sum((v - statistics.mean(numeric)) ** 3 for v in numeric) / n / (statistics.stdev(numeric) ** 3) if n >= 3 and statistics.stdev(numeric) > 0 else 0.0,
        "kurtosis": sum((v - statistics.mean(numeric)) ** 4 for v in numeric) / n / (statistics.stdev(numeric) ** 4) - 3 if n >= 4 and statistics.stdev(numeric) > 0 else 0.0,
    }
