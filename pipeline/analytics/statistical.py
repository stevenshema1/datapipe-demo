from __future__ import annotations

import math
from typing import Any

from pipeline.core.datatable import DataTable
from pipeline.exceptions import AnalysisError


def chi_square_independence(
    table: DataTable,
    col1: str,
    col2: str,
) -> dict[str, Any]:
    if col1 not in table.columns or col2 not in table.columns:
        raise AnalysisError(f"Column '{col1 if col1 not in table.columns else col2}' not found")
    n = table.shape[0]
    if n == 0:
        raise AnalysisError("Table is empty")

    vals1 = table[col1]
    vals2 = table[col2]
    if len(vals1) != len(vals2):
        raise AnalysisError("Column length mismatch")

    levels1 = sorted(set(v for v in vals1 if v is not None))
    levels2 = sorted(set(v for v in vals2 if v is not None))

    if len(levels1) < 2 or len(levels2) < 2:
        return {"statistic": 0.0, "p_value": 1.0, "degrees_of_freedom": 0, "expected": [], "observed": []}

    observed: list[list[float]] = [[0.0] * len(levels2) for _ in range(len(levels1))]
    l1_index = {l: i for i, l in enumerate(levels1)}
    l2_index = {l: i for i, l in enumerate(levels2)}
    row_totals = [0.0] * len(levels1)
    col_totals = [0.0] * len(levels2)

    for v1, v2 in zip(vals1, vals2):
        if v1 is None or v2 is None:
            continue
        i, j = l1_index[v1], l2_index[v2]
        observed[i][j] += 1.0
        row_totals[i] += 1.0
        col_totals[j] += 1.0

    total = sum(row_totals)
    if total == 0:
        return {"statistic": 0.0, "p_value": 1.0, "degrees_of_freedom": 0, "expected": [], "observed": []}

    expected: list[list[float]] = [[0.0] * len(levels2) for _ in range(len(levels1))]
    for i in range(len(levels1)):
        for j in range(len(levels2)):
            expected[i][j] = row_totals[i] * col_totals[j] / total

    chi2 = 0.0
    for i in range(len(levels1)):
        for j in range(len(levels2)):
            if expected[i][j] > 0:
                chi2 += (observed[i][j] - expected[i][j]) ** 2 / expected[i][j]

    dof = (len(levels1) - 1) * (len(levels2) - 1)
    p_value = 1.0 - _chi_square_cdf(chi2, dof) if dof > 0 else 1.0

    return {
        "statistic": round(chi2, 6),
        "p_value": round(p_value, 6),
        "degrees_of_freedom": dof,
        "levels_col1": levels1,
        "levels_col2": levels2,
        "expected": expected,
        "observed": observed,
    }


def _chi_square_cdf(x: float, k: int) -> float:
    if x <= 0:
        return 0.0
    return _lower_incomplete_gamma(k / 2.0, x / 2.0) / math.gamma(k / 2.0)


def _lower_incomplete_gamma(a: float, x: float, iterations: int = 200) -> float:
    if x == 0:
        return 0.0
    result = 1.0 / a
    term = 1.0 / a
    for n in range(1, iterations + 1):
        term *= x / (a + n)
        result += term
        if abs(term) < 1e-15:
            break
    return result * math.exp(-x) * (x ** a)


def anova_one_way(
    table: DataTable,
    value_col: str,
    group_col: str,
) -> dict[str, Any]:
    if value_col not in table.columns or group_col not in table.columns:
        raise AnalysisError(f"Column not found")
    n = table.shape[0]
    if n == 0:
        raise AnalysisError("Table is empty")

    vals = table[value_col]
    groups = table[group_col]
    if len(vals) != len(groups):
        raise AnalysisError("Column length mismatch")

    group_data: dict[str, list[float]] = {}
    for v, g in zip(vals, groups):
        if v is None or g is None:
            continue
        group_data.setdefault(str(g), []).append(float(v))

    if len(group_data) < 2:
        return {"statistic": 0.0, "p_value": 1.0, "df_between": 0, "df_within": 0}

    all_values = [v for lst in group_data.values() for v in lst]
    grand_mean = sum(all_values) / len(all_values) if all_values else 0.0

    ss_between = 0.0
    ss_within = 0.0
    for vals_list in group_data.values():
        group_mean = sum(vals_list) / len(vals_list) if vals_list else 0.0
        ss_between += len(vals_list) * (group_mean - grand_mean) ** 2
        ss_within += sum((v - group_mean) ** 2 for v in vals_list)

    df_between = len(group_data) - 1
    df_within = len(all_values) - len(group_data)
    if df_between == 0 or df_within == 0:
        return {"statistic": 0.0, "p_value": 1.0, "df_between": df_between, "df_within": df_within}

    ms_between = ss_between / df_between
    ms_within = ss_within / df_within
    f_stat = ms_between / ms_within if ms_within > 0 else 0.0

    p_value = 1.0 - _f_cdf(f_stat, df_between, df_within)

    return {
        "statistic": round(f_stat, 6),
        "p_value": round(p_value, 6),
        "df_between": df_between,
        "df_within": df_within,
        "ss_between": round(ss_between, 4),
        "ss_within": round(ss_within, 4),
        "groups": {k: {"count": len(v), "mean": round(sum(v) / len(v), 4)} for k, v in group_data.items()},
    }


def _f_cdf(x: float, d1: int, d2: int) -> float:
    if x <= 0:
        return 0.0
    a = d2 / (d2 + d1 * x)
    return 1.0 - _regularized_beta(a, d2 / 2.0, d1 / 2.0)


def _regularized_beta(x: float, a: float, b: float, iterations: int = 200) -> float:
    if x < 0 or x > 1:
        return 0.0
    if x == 0 or x == 1:
        return x

    front = math.exp(
        math.lgamma(a + b) - math.lgamma(a) - math.lgamma(b)
        + a * math.log(x) + b * math.log(1.0 - x)
    )

    continued_fraction = 1.0
    for i in range(iterations, 0, -1):
        continued_fraction = 1 + (a + b - 1) * i * x / ((a + 2 * i) * (a + 2 * i + 1) + continued_fraction)
        continued_fraction = 1 + (a + i) * (b - i) * x / ((a + 2 * i) * (a + 2 * i - 1) + continued_fraction)

    return front / continued_fraction


def describe_numeric(table: DataTable, column: str) -> dict[str, float]:
    if column not in table.columns:
        raise AnalysisError(f"Column '{column}' not found")
    vals = [float(v) for v in table[column] if v is not None]
    if not vals:
        raise AnalysisError(f"No numeric values in column '{column}'")
    n = len(vals)
    sorted_vals = sorted(vals)
    mean = sum(vals) / n
    variance = sum((v - mean) ** 2 for v in vals) / n
    std = math.sqrt(variance)
    q1 = sorted_vals[n // 4]
    q2 = sorted_vals[n // 2] if n % 2 == 1 else (sorted_vals[n // 2 - 1] + sorted_vals[n // 2]) / 2
    q3 = sorted_vals[(3 * n) // 4]
    iqr_val = q3 - q1
    return {
        "count": n,
        "mean": round(mean, 6),
        "std": round(std, 6),
        "min": round(sorted_vals[0], 6),
        "q1": round(q1, 6),
        "median": round(q2, 6),
        "q3": round(q3, 6),
        "max": round(sorted_vals[-1], 6),
        "iqr": round(iqr_val, 6),
        "variance": round(variance, 6),
    }


def describe_categorical(table: DataTable, column: str) -> dict[str, Any]:
    if column not in table.columns:
        raise AnalysisError(f"Column '{column}' not found")
    vals = table[column]
    total = len(vals)
    non_null = [v for v in vals if v is not None]
    null_count = total - len(non_null)
    from collections import Counter
    counts = Counter(non_null)
    unique = len(counts)
    most_common = counts.most_common(5)
    return {
        "total": total,
        "null_count": null_count,
        "unique": unique,
        "most_common": [(k, v) for k, v in most_common],
        "frequencies": dict(counts),
    }


def cross_tabulation(
    table: DataTable,
    row_col: str,
    col_col: str,
    normalize: bool = False,
) -> dict[str, Any]:
    if row_col not in table.columns or col_col not in table.columns:
        raise AnalysisError("Columns not found")
    rows_vals = table[row_col]
    cols_vals = table[col_col]

    row_levels = sorted(set(v for v in rows_vals if v is not None))
    col_levels = sorted(set(v for v in cols_vals if v is not None))

    matrix: list[list[float]] = [[0.0] * len(col_levels) for _ in range(len(row_levels))]
    r_idx = {l: i for i, l in enumerate(row_levels)}
    c_idx = {l: j for j, l in enumerate(col_levels)}

    for rv, cv in zip(rows_vals, cols_vals):
        if rv is None or cv is None:
            continue
        matrix[r_idx[rv]][c_idx[cv]] += 1.0

    if normalize:
        total = sum(sum(row) for row in matrix)
        if total > 0:
            matrix = [[v / total for v in row] for row in matrix]

    return {
        "row_column": row_col,
        "col_column": col_col,
        "row_levels": row_levels,
        "col_levels": col_levels,
        "matrix": matrix,
    }
