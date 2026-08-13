"""Core type definitions and utilities for the pipeline framework.

This module defines the fundamental data types (DataType enum), column
and schema metadata (Column, Schema), and utility functions for type
inference, null detection, and value coercion. These are the building
blocks used by DataTable and all downstream pipeline components.
"""

from __future__ import annotations

import datetime
from enum import Enum
from typing import Any


class DataType(Enum):
    """Enumeration of supported data types.

    Members:
        STRING: Text data.
        INTEGER: Whole-number integer data.
        FLOAT: Floating-point numeric data.
        BOOLEAN: Boolean (True/False) data.
        DATE: Calendar date (no time component).
        DATETIME: Date with time component.
        NULL: Placeholder type for all-null columns.
    """
    STRING = "string"
    INTEGER = "integer"
    FLOAT = "float"
    BOOLEAN = "boolean"
    DATE = "date"
    DATETIME = "datetime"
    NULL = "null"


NULL_VALUES: set[Any] = {"", "NA", "N/A", "null", "NULL", "None", "nan", "NaN", "?"}


class Column:
    """A named column with an associated data type and nullability flag.

    Attributes:
        name: The column name.
        dtype: The DataType of the column.
        nullable: Whether the column allows None values.
    """
    def __init__(self, name: str, dtype: DataType, nullable: bool = True):
        """Initialize a Column.

        Args:
            name: Column name.
            dtype: Data type of the column.
            nullable: Whether the column permits null values.
        """
        self.name = name
        self.dtype = dtype
        self.nullable = nullable

    def __repr__(self) -> str:
        """Return a debug-friendly string representation."""
        return f"Column({self.name}, {self.dtype.value}, nullable={self.nullable})"

    def __eq__(self, other: object) -> bool:
        """Compare two Columns for equality by name, dtype, and nullable."""
        if not isinstance(other, Column):
            return NotImplemented
        return self.name == other.name and self.dtype == other.dtype and self.nullable == other.nullable


class Schema:
    """Tracks column definitions and provides fast name-based column lookup.

    Attributes:
        columns: Ordered list of Column objects in the schema.
    """
    def __init__(self, columns: list[Column]):
        """Initialize a Schema.

        Args:
            columns: Ordered list of Column objects.
        """
        self.columns = columns
        self._name_index: dict[str, int] = {c.name: i for i, c in enumerate(columns)}

    def __getitem__(self, name: str) -> Column:
        """Look up a Column by name using bracket notation.

        Args:
            name: Column name.

        Returns:
            The matching Column object.

        Raises:
            KeyError: If the column name is not found.
        """
        idx = self._name_index.get(name)
        if idx is None:
            raise KeyError(f"Column '{name}' not found in schema")
        return self.columns[idx]

    def __len__(self) -> int:
        """Return the number of columns in the schema."""
        return len(self.columns)

    def __repr__(self) -> str:
        """Return a string representation listing all columns."""
        cols = ", ".join(str(c) for c in self.columns)
        return f"Schema({cols})"

    def index_of(self, name: str) -> int:
        """Return the positional index of a column by name.

        Args:
            name: Column name.

        Returns:
            Zero-based index into the columns list.

        Raises:
            KeyError: If the column name is not found.
        """
        idx = self._name_index.get(name)
        if idx is None:
            raise KeyError(f"Column '{name}' not found in schema")
        return idx


def is_null_value(v: Any) -> bool:
    """Check whether a value should be treated as null/missing.

    None, empty strings, and common null-representing strings
    (e.g. "NA", "null", "NaN") are considered null.

    Args:
        v: Value to check.

    Returns:
        True if the value is null, False otherwise.
    """
    if v is None:
        return True
    try:
        return v in NULL_VALUES  # type: ignore[comparison-overlap]
    except TypeError:
        return False


def infer_type(values: list[Any]) -> DataType:
    """Infer the most specific DataType from a list of values.

    Examines the Python types of non-null values. When multiple types
    are found, a best-fit type is chosen (e.g. INTEGER + FLOAT -> FLOAT).
    Falls back to STRING for heterogeneous or unrecognized types.

    Args:
        values: List of values to analyze.

    Returns:
        The inferred DataType.
    """
    if not values:
        return DataType.STRING
    non_null = [v for v in values if not is_null_value(v) and str(v).strip() != ""]
    if not non_null:
        return DataType.NULL
    types_found: set[DataType] = set()
    for v in non_null:
        if isinstance(v, bool):
            types_found.add(DataType.BOOLEAN)
        elif isinstance(v, int):
            types_found.add(DataType.INTEGER)
        elif isinstance(v, float):
            types_found.add(DataType.FLOAT)
        elif isinstance(v, datetime.datetime):
            types_found.add(DataType.DATETIME)
        elif isinstance(v, datetime.date):
            types_found.add(DataType.DATE)
        elif isinstance(v, str):
            t = _infer_string_type(v)
            types_found.add(t)
        else:
            types_found.add(DataType.STRING)
    if len(types_found) == 1:
        return next(iter(types_found))
    for combo in [(DataType.INTEGER, DataType.FLOAT)]:
        if types_found == set(combo):
            return DataType.FLOAT
    return DataType.STRING


def _infer_string_type(value: str) -> DataType:
    v = value.strip()
    if v.lower() in ("true", "false"):
        return DataType.BOOLEAN
    if v in ("1", "0") and len(v) == 1:
        try:
            int(v)
            return DataType.INTEGER
        except ValueError:
            pass
    try:
        int(v)
        return DataType.INTEGER
    except ValueError:
        pass
    try:
        float(v)
        return DataType.FLOAT
    except ValueError:
        pass
    for fmt in ("%Y-%m-%d", "%Y/%m/%d", "%d-%m-%Y", "%m/%d/%Y"):
        try:
            datetime.datetime.strptime(v, fmt)
            return DataType.DATE
        except ValueError:
            pass
    for fmt in ("%Y-%m-%dT%H:%M:%S", "%Y-%m-%d %H:%M:%S", "%Y-%m-%dT%H:%M:%S.%f"):
        try:
            datetime.datetime.strptime(v, fmt)
            return DataType.DATETIME
        except ValueError:
            pass
    return DataType.STRING


def coerce_value(value: Any, target: DataType) -> Any:
    """Coerce a single value to the target DataType.

    Handles null-like values (None, "NA", "null", etc.) by returning None.
    For STRING targets the string representation is returned; for numeric,
    boolean, date, and datetime targets the string is parsed accordingly.

    Args:
        value: The raw value to coerce.
        target: The target DataType.

    Returns:
        The coerced value, or None for null-like inputs.

    Raises:
        ValueError: If the value cannot be coerced to DATE or DATETIME.
    """
    if value is None:
        return None
    try:
        if value in NULL_VALUES:
            return None
    except TypeError:
        pass
    if isinstance(value, (dict, list)):
        return value
    if str(value).strip() == "":
        return None
    s = str(value).strip()
    if target == DataType.STRING:
        return s
    elif target == DataType.INTEGER:
        return int(float(s))
    elif target == DataType.FLOAT:
        return float(s)
    elif target == DataType.BOOLEAN:
        return s.lower() in ("true", "1", "yes")
    elif target == DataType.DATE:
        for fmt in ("%Y-%m-%d", "%Y/%m/%d", "%d-%m-%Y", "%m/%d/%Y"):
            try:
                return datetime.datetime.strptime(s, fmt).date()
            except ValueError:
                pass
        raise ValueError(f"Cannot coerce '{value}' to DATE")
    elif target == DataType.DATETIME:
        for fmt in ("%Y-%m-%dT%H:%M:%S", "%Y-%m-%d %H:%M:%S", "%Y-%m-%dT%H:%M:%S.%f"):
            try:
                return datetime.datetime.strptime(s, fmt)
            except ValueError:
                pass
        raise ValueError(f"Cannot coerce '{value}' to DATETIME")
    return s
