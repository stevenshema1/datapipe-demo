"""Categorical encoding transforms for DataTable.

Provides one-hot encoding and label encoding for string or
categorical columns.
"""

from __future__ import annotations

from typing import Any

from pipeline.core.datatable import DataTable


def one_hot_encode(table: DataTable, column: str, drop_first: bool = False) -> DataTable:
    """Apply one-hot encoding to a categorical column.

    Each unique value becomes a new binary column named
    ``{column}_{value}``. The original column is dropped.

    Args:
        table: Input DataTable.
        column: Name of the column to encode.
        drop_first: If ``True``, omit the first category to avoid
            multicollinearity.

    Returns:
        A new DataTable with one-hot encoded columns.
    """
    col_data = table.get_column(column)
    unique = sorted(set(v for v in col_data if v is not None), key=lambda x: str(x))
    if drop_first:
        unique = unique[1:]

    result = table.copy()
    result.drop_column(column)

    for val in unique:
        new_col_name = f"{column}_{val}"
        new_col = [1 if v == val else 0 for v in col_data]
        result.add_column(new_col_name, new_col)

    return result


def label_encode(table: DataTable, column: str) -> DataTable:
    """Apply label encoding to a categorical column.

    Each unique value is mapped to an integer (0, 1, 2, ...) based on
    sorted order. Null values are encoded as -1.

    Args:
        table: Input DataTable.
        column: Name of the column to encode.

    Returns:
        A new DataTable with the column replaced by integer labels.
    """
    col_data = table.get_column(column)
    unique = sorted(set(v for v in col_data if v is not None), key=lambda x: str(x))
    mapping = {v: i for i, v in enumerate(unique)}

    result = table.copy()
    new_col = [mapping.get(v, -1) for v in col_data]
    result.set_column(column, new_col)

    return result
