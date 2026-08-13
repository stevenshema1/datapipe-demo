"""Utility functions for handling edge cases in data processing.

Includes helpers for empty-table warnings, safe division, column
validation, and BOM (byte-order mark) stripping.
"""

from __future__ import annotations

from typing import Any

from pipeline.core.datatable import DataTable


def check_empty_table(table: DataTable, name: str = "table") -> None:
    """Emit a warning if the table contains no rows.

    Args:
        table: The DataTable to inspect.
        name: Label for the table used in the warning message.
    """
    if table.nrows == 0:
        import warnings
        warnings.warn(f"Warning: {name} is empty (no data rows)")


def safe_divide(numerator: float, denominator: float, default: float = 0.0) -> float:
    """Divide two numbers, returning a default on division by zero.

    Args:
        numerator: The dividend.
        denominator: The divisor.
        default: Value returned when *denominator* is zero (default 0.0).

    Returns:
        The quotient, or *default* if *denominator* is zero.
    """
    if denominator == 0:
        return default
    return numerator / denominator


def ensure_column_exists(table: DataTable, column: str) -> None:
    """Raise ValueError if *column* is not present in *table*.

    Args:
        table: The DataTable to check.
        column: Name of the required column.

    Raises:
        ValueError: If the column is not found.
    """
    if column not in table.columns:
        raise ValueError(f"Column '{column}' not found in table (columns: {table.columns})")


def ensure_numeric_column(table: DataTable, column: str) -> None:
    """Raise ValueError if *column* is missing or contains no numeric values.

    Args:
        table: The DataTable to check.
        column: Name of the column to validate.

    Raises:
        ValueError: If the column is missing or has no numeric values.
    """
    ensure_column_exists(table, column)
    col_data = table.get_column(column)
    numeric = [v for v in col_data if v is not None and isinstance(v, (int, float))]
    if not numeric:
        raise ValueError(f"Column '{column}' has no numeric values")


def handle_bom(text: str) -> str:
    """Strip a leading UTF-8 BOM character from a string.

    Args:
        text: Input string that may start with ``\\ufeff``.

    Returns:
        The string with the BOM removed, or unchanged if no BOM is present.
    """
    BOM = "\ufeff"
    if text.startswith(BOM):
        return text[1:]
    return text


def handle_bom_on_list(headers: list[str]) -> list[str]:
    """Strip BOM from the first element of a header list.

    Args:
        headers: List of header strings.

    Returns:
        The same list with the BOM removed from the first element.
    """
    if not headers:
        return headers
    return [handle_bom(h) if i == 0 else h for i, h in enumerate(headers)]
