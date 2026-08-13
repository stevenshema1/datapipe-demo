"""Schema inference and validation utilities.

Provides functions to infer a schema from a DataTable, compare a
table against an expected schema, and detect drift between two
tables over time.
"""

from __future__ import annotations

from typing import Any

from pipeline.core.datatable import DataTable
from pipeline.core.types import Column, DataType, Schema, infer_type


def infer_schema(table: DataTable, sample_size: int | None = None) -> Schema:
    """Infer a Schema from a DataTable by examining column data.

    Optionally limits the inspection to a sample of rows for large
    tables.

    Args:
        table: The DataTable to analyse.
        sample_size: If given and smaller than the number of rows,
            only the first *sample_size* rows are examined.

    Returns:
        A Schema describing the columns, their inferred types, and
        nullability.
    """
    if sample_size and table.nrows > sample_size:
        sample = table.head(sample_size)
    else:
        sample = table

    columns = []
    for col_name in sample.columns:
        col_data = sample.get_column(col_name)
        dtype = infer_type(col_data)
        null_count = sum(1 for v in col_data if v is None)
        columns.append(Column(col_name, dtype, nullable=null_count > 0))

    return Schema(columns)


def validate_schema(table: DataTable, expected_schema: Schema, strict: bool = False) -> list[str]:
    """Validate a table's schema against an expected schema definition.

    Checks for missing columns, unexpected columns (when *strict*
    is True), and data type mismatches.

    Args:
        table: The DataTable to validate.
        expected_schema: The schema that *table* is expected to match.
        strict: If True, extra columns not in *expected_schema* are
            reported as errors.

    Returns:
        A list of human-readable error messages (empty if valid).
    """
    errors: list[str] = []
    actual_cols = {c.name for c in table.schema.columns}
    expected_cols = {c.name for c in expected_schema.columns}

    missing = expected_cols - actual_cols
    for col in sorted(missing):
        errors.append(f"Missing column: '{col}'")

    extra = actual_cols - expected_cols
    if strict and extra:
        for col in sorted(extra):
            errors.append(f"Unexpected column: '{col}'")

    for col in expected_schema.columns:
        if col.name in actual_cols:
            actual_col = table.schema[col.name]
            if col.dtype != actual_col.dtype:
                errors.append(
                    f"Column '{col.name}' type mismatch: expected {col.dtype.value}, got {actual_col.dtype.value}"
                )

    return errors


def detect_schema_drift(
    reference: DataTable,
    current: DataTable,
    tolerance: float = 0.1,
) -> list[dict[str, Any]]:
    """Detect structural differences between two DataTables.

    Compares column presence, null ratios, and inferred data types
    between a reference table and a current table.  A drift entry is
    reported when the absolute difference in null ratio exceeds
    *tolerance* or when the inferred type changes.

    Args:
        reference: The baseline DataTable.
        current: The DataTable to compare against the baseline.
        tolerance: Maximum allowed absolute change in null ratio
            before a drift entry is emitted.  Defaults to 0.1.

    Returns:
        A list of dicts, each describing a single drift issue with
        keys ``column``, ``issue``, and ``detail``.
    """
    drift_report: list[dict[str, Any]] = []

    for col_name in reference.columns:
        if col_name not in current.columns:
            drift_report.append({
                "column": col_name,
                "issue": "missing",
                "detail": "Column present in reference but missing in current",
            })
            continue

        ref_data = reference.get_column(col_name)
        cur_data = current.get_column(col_name)

        ref_null_ratio = sum(1 for v in ref_data if v is None) / len(ref_data) if ref_data else 0
        cur_null_ratio = sum(1 for v in cur_data if v is None) / len(cur_data) if cur_data else 0

        if abs(ref_null_ratio - cur_null_ratio) > tolerance:
            drift_report.append({
                "column": col_name,
                "issue": "null_ratio_drift",
                "detail": f"Null ratio changed from {ref_null_ratio:.2f} to {cur_null_ratio:.2f}",
            })

        ref_dtype = infer_type(ref_data)
        cur_dtype = infer_type(cur_data)
        if ref_dtype != cur_dtype:
            drift_report.append({
                "column": col_name,
                "issue": "type_drift",
                "detail": f"Type changed from {ref_dtype.value} to {cur_dtype.value}",
            })

    for col_name in current.columns:
        if col_name not in reference.columns:
            drift_report.append({
                "column": col_name,
                "issue": "new_column",
                "detail": "Column present in current but missing in reference",
            })

    return drift_report
