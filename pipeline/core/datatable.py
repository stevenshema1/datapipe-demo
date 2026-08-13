"""Columnar data table — the core data structure for storing and manipulating structured data.

The module provides the DataTable class, which stores data column-wise with
an associated Schema. It offers a rich API for filtering, sorting, aggregation,
reshaping, I/O, and more — inspired by pandas DataFrames.
"""

from __future__ import annotations

import copy
import csv
import io
import json
import math
import random
import statistics
from typing import Any, Callable, Literal

from pipeline.core.types import Column, DataType, Schema, coerce_value, infer_type


class DataTable:
    """A columnar data table that stores, manipulates, and exports structured data.

    DataTable is the core data structure of the pipeline. It stores data column-wise
    (each column is a list of values) with an associated Schema that tracks column
    names, types, and metadata. The class provides a pandas-like API for data
    manipulation including filtering, sorting, aggregation, reshaping, and I/O.

    Args:
        schema: Optional Schema defining column names and types. If omitted,
            a schema is inferred from the provided data.
        data: Optional dict of column name to list of values. Types are
            inferred automatically via infer_type().

    Attributes:
        schema: The Schema object tracking column definitions.
    """

    def __init__(self, schema: Schema | None = None, data: dict[str, list[Any]] | None = None):
        """Initialize a DataTable with an optional schema and data dict.

        If a schema is provided, columns are defined by it and data values
        are coerced to the declared types. If only data is provided, the
        schema is inferred automatically via infer_type().

        Args:
            schema: Pre-defined Schema for column names and types.
            data: Dict mapping column names to lists of values.
        """
        if data is not None:
            columns = []
            for name, values in data.items():
                inferred = infer_type(values)
                columns.append(Column(name, inferred))
            schema = Schema(columns)
        self.schema = schema or Schema([])
        self._data: dict[str, list[Any]] = {}
        if data:
            for col in self.schema.columns:
                raw = data.get(col.name, [])
                self._data[col.name] = [coerce_value(v, col.dtype) for v in raw]
        self._nrows = len(next(iter(self._data.values()), []))

    @classmethod
    def from_columns(cls, columns: dict[str, list[Any]]) -> DataTable:
        """Create a DataTable from a dict of column-name to value-list.

        Args:
            columns: Mapping of column names to lists of values.

        Returns:
            A new DataTable with inferred column types.
        """
        return cls(data=columns)

    @classmethod
    def from_dicts(cls, rows: list[dict[str, Any]]) -> DataTable:
        """Create a DataTable from a list of dicts (row-oriented).

        Each dict in the list represents one row. All keys across all dicts
        are collected into columns; missing keys become None.

        Args:
            rows: List of dicts, each representing a row.

        Returns:
            A new DataTable with columns derived from dict keys.
        """
        if not rows:
            return cls(data={})
        cols: dict[str, list[Any]] = {k: [] for k in rows[0]}
        for row in rows:
            for k in cols:
                cols[k].append(row.get(k))
        return cls(data=cols)

    @classmethod
    def from_records(cls, records: list[list[Any]], columns: list[str]) -> DataTable:
        """Create a DataTable from a list of lists and a column-name list.

        Each inner list represents one row. Values are mapped to columns
        by position, and extra values beyond len(columns) are ignored.

        Args:
            records: List of lists, each representing a row's values.
            columns: Column names for the table.

        Returns:
            A new DataTable.
        """
        data = {columns[i]: [] for i in range(len(columns))}
        for rec in records:
            for i, val in enumerate(rec):
                if i < len(columns):
                    data[columns[i]].append(val)
        return cls(data=data)

    @property
    def columns(self) -> list[str]:
        """Return the list of column names in schema order."""
        return [c.name for c in self.schema.columns]

    @property
    def nrows(self) -> int:
        """Return the number of rows in the table."""
        return self._nrows

    @property
    def shape(self) -> tuple[int, int]:
        """Return (row_count, column_count) as a tuple."""
        return (self._nrows, len(self.schema.columns))

    def get_dtypes(self) -> dict[str, str]:
        """Return a mapping of column name to its data type string.

        Returns:
            Dict like {'age': 'integer', 'name': 'string'}.
        """
        return {c.name: c.dtype.value for c in self.schema.columns}

    def info(self) -> str:
        """Return a human-readable summary of the table schema and null counts.

        Returns:
            Multi-line string with column names, types, and non-null counts.
        """
        lines = [f"DataTable: {self._nrows} rows x {len(self.columns)} columns"]
        for col in self.schema.columns:
            non_null = sum(1 for v in self._data[col.name] if v is not None)
            lines.append(f"  {col.name:<20} {col.dtype.value:<8} {non_null}/{self._nrows} non-null")
        return "\n".join(lines)

    def memory_usage(self, deep: bool = False) -> int:
        """Estimate the memory consumed by the table data.

        Args:
            deep: If True, include the size of string contents.

        Returns:
            Estimated total bytes used by stored values.
        """
        total = 0
        for col in self.columns:
            for v in self._data[col]:
                if v is not None:
                    total += 28
                    if deep:
                        total += len(str(v))
        return total

    def get_column(self, name: str) -> list[Any]:
        """Return the raw list of values for a named column.

        Args:
            name: Column name.

        Returns:
            List of values (may contain None).

        Raises:
            KeyError: If the column does not exist.
        """
        if name not in self._data:
            raise KeyError(f"Column '{name}' not found")
        return self._data[name]

    def set_column(self, name: str, values: list[Any]) -> None:
        """Set or replace a column's values, inferring its type.

        If the column exists, its values and type are replaced in-place.
        If it does not exist, it is appended as a new column.

        Args:
            name: Column name.
            values: New values for the column.

        Raises:
            ValueError: If values length does not match current row count.
        """
        if len(values) != self._nrows and self._nrows > 0:
            raise ValueError(f"Expected {self._nrows} values, got {len(values)}")
        dtype = infer_type(values)
        col_idx = None
        for i, c in enumerate(self.schema.columns):
            if c.name == name:
                col_idx = i
                break
        if col_idx is not None:
            self.schema.columns[col_idx] = Column(name, dtype)
        else:
            self.schema.columns.append(Column(name, dtype))
            self.schema._name_index[name] = len(self.schema.columns) - 1
        self._data[name] = [coerce_value(v, dtype) for v in values]
        if self._nrows == 0:
            self._nrows = len(values)

    def add_column(self, name: str, values: list[Any]) -> None:
        """Add a new column to the table.

        Args:
            name: Column name (must not already exist).
            values: Values for the new column.

        Raises:
            ValueError: If a column with the given name already exists.
        """
        if name in self._data:
            raise ValueError(f"Column '{name}' already exists")
        self.set_column(name, values)

    def drop_column(self, name: str) -> None:
        """Remove a column from the table by name.

        Args:
            name: Column name to remove.

        Raises:
            KeyError: If the column does not exist.
        """
        if name not in self._data:
            raise KeyError(f"Column '{name}' not found")
        del self._data[name]
        idx = self.schema._name_index.pop(name)
        self.schema.columns.pop(idx)
        for i in range(idx, len(self.schema.columns)):
            self.schema._name_index[self.schema.columns[i].name] = i

    def rename_column(self, old_name: str, new_name: str) -> None:
        """Rename an existing column.

        Args:
            old_name: Current column name.
            new_name: Desired new column name.

        Raises:
            KeyError: If old_name does not exist.
            ValueError: If new_name already exists.
        """
        if old_name not in self._data:
            raise KeyError(f"Column '{old_name}' not found")
        if new_name in self._data:
            raise ValueError(f"Column '{new_name}' already exists")
        self._data[new_name] = self._data.pop(old_name)
        idx = self.schema._name_index.pop(old_name)
        self.schema.columns[idx].name = new_name
        self.schema._name_index[new_name] = idx

    def head(self, n: int = 5) -> DataTable:
        """Return the first n rows as a new DataTable.

        Args:
            n: Number of rows (default 5).

        Returns:
            A new DataTable with the first n rows.
        """
        n = min(n, self._nrows)
        result = {}
        for col in self.columns:
            result[col] = self._data[col][:n]
        return DataTable(data=result)

    def tail(self, n: int = 5) -> DataTable:
        """Return the last n rows as a new DataTable.

        Args:
            n: Number of rows (default 5).

        Returns:
            A new DataTable with the last n rows.
        """
        n = min(n, self._nrows)
        start = self._nrows - n
        result = {}
        for col in self.columns:
            result[col] = self._data[col][start:]
        return DataTable(data=result)

    def select(self, *columns: str) -> DataTable:
        """Select a subset of columns by name.

        Args:
            *columns: Column names to include.

        Returns:
            A new DataTable containing only the specified columns.

        Raises:
            KeyError: If any named column does not exist.
        """
        missing = [c for c in columns if c not in self._data]
        if missing:
            raise KeyError(f"Columns not found: {missing}")
        result = {c: self._data[c] for c in columns}
        return DataTable(data=result)

    def filter(self, predicate: Callable[[dict[str, Any]], bool]) -> DataTable:
        """Filter rows by a predicate function.

        The predicate receives each row as a dict of column->value and
        should return True to keep the row.

        Args:
            predicate: Callable that takes a row dict and returns bool.

        Returns:
            A new DataTable containing only matching rows.
        """
        result: dict[str, list[Any]] = {c: [] for c in self.columns}
        for i in range(self._nrows):
            row = {c: self._data[c][i] for c in self.columns}
            if predicate(row):
                for c in self.columns:
                    result[c].append(self._data[c][i])
        return DataTable(data=result)

    def sort(self, by: str, ascending: bool = True) -> DataTable:
        """Sort the table by a specified column.

        None values are sorted to the end regardless of ascending/descending.

        Args:
            by: Column name to sort by.
            ascending: Sort ascending if True (default), descending if False.

        Returns:
            A new sorted DataTable.

        Raises:
            KeyError: If the sort column does not exist.
        """
        if by not in self._data:
            raise KeyError(f"Column '{by}' not found")
        col_data = self._data[by]
        indices = list(range(self._nrows))
        indices.sort(key=lambda i: _sort_key(col_data[i]), reverse=not ascending)
        result = {}
        for c in self.columns:
            result[c] = [self._data[c][i] for i in indices]
        return DataTable(data=result)

    def iter_rows(self) -> list[dict[str, Any]]:
        """Return all rows as a list of dicts (column -> value).

        Returns:
            List of dicts, one per row.
        """
        return [{c: self._data[c][i] for c in self.columns} for i in range(self._nrows)]

    def to_dicts(self) -> list[dict[str, Any]]:
        """Alias for iter_rows(); returns rows as a list of dicts."""
        return self.iter_rows()

    def copy(self) -> DataTable:
        """Create a deep copy of the table, including schema and data.

        Returns:
            A new independent DataTable.
        """
        return DataTable(
            schema=copy.deepcopy(self.schema),
            data={c: list(self._data[c]) for c in self.columns},
        )

    def sample(self, n: int = 5, seed: int | None = None) -> DataTable:
        """Randomly sample n rows from the table.

        Args:
            n: Number of rows to sample.
            seed: Optional random seed for reproducibility.

        Returns:
            A new DataTable with n randomly selected rows.
        """
        if seed is not None:
            random.seed(seed)
        n = min(n, self._nrows)
        indices = random.sample(range(self._nrows), n)
        result = {}
        for c in self.columns:
            result[c] = [self._data[c][i] for i in indices]
        return DataTable(data=result)

    def sample_frac(self, fraction: float = 0.1, seed: int | None = None) -> DataTable:
        """Randomly sample a fraction of rows.

        Args:
            fraction: Fraction of rows to sample (0.0 to 1.0).
            seed: Optional random seed.

        Returns:
            A new DataTable with len = max(1, int(nrows * fraction)).
        """
        n = max(1, int(self._nrows * fraction))
        return self.sample(n=n, seed=seed)

    def apply(self, column: str, func: Callable[[Any], Any]) -> DataTable:
        """Apply a function element-wise to a column, returning a new table.

        Args:
            column: Column name to transform.
            func: Function that maps a single value to a new value.

        Returns:
            A new DataTable with the transformed column.
        """
        result = self.copy()
        result.set_column(column, [func(v) for v in self._data[column]])
        return result

    def map_column(self, column: str, mapping: dict[Any, Any], default: Any = None) -> DataTable:
        """Map column values through a lookup dict.

        Args:
            column: Column name to transform.
            mapping: Dict of old_value -> new_value.
            default: Default if a value is not in the mapping.

        Returns:
            A new DataTable with mapped values.
        """
        result = self.copy()
        result.set_column(column, [mapping.get(v, default) for v in self._data[column]])
        return result

    def replace(self, column: str, to_replace: Any, value: Any) -> DataTable:
        """Replace all occurrences of a specific value in a column.

        Args:
            column: Column name.
            to_replace: Value to find and replace.
            value: Replacement value.

        Returns:
            A new DataTable.
        """
        return self.apply(column, lambda v: value if v == to_replace else v)

    def where(self, column: str, condition: Callable[[Any], bool], other: Any = None) -> DataTable:
        """Replace values that don't match a condition with a default.

        Args:
            column: Column name.
            condition: Callable that returns True for values to keep.
            other: Replacement value for values failing the condition.

        Returns:
            A new DataTable.
        """
        result = self.copy()
        new_vals = [v if condition(v) else other for v in self._data[column]]
        result.set_column(column, new_vals)
        return result

    def clip(self, column: str, lower: Any | None = None, upper: Any | None = None) -> DataTable:
        """Clip values in a column to a specified range.

        Values below lower become lower; values above upper become upper.

        Args:
            column: Column name.
            lower: Minimum allowed value (None = no lower bound).
            upper: Maximum allowed value (None = no upper bound).

        Returns:
            A new DataTable with clipped values.
        """
        result = self.copy()
        new_vals = list(self._data[column])
        for i, v in enumerate(new_vals):
            if v is not None:
                if lower is not None and v < lower:
                    new_vals[i] = lower
                if upper is not None and v > upper:
                    new_vals[i] = upper
        result.set_column(column, new_vals)
        return result

    def abs_col(self, column: str) -> DataTable:
        """Compute the absolute value of each element in a column.

        Args:
            column: Column name (values should be numeric).

        Returns:
            A new DataTable with absolute values.
        """
        return self.apply(column, lambda v: abs(v) if isinstance(v, (int, float)) else v)

    def cumsum(self, column: str) -> DataTable:
        """Compute cumulative sum of a column.

        None values are treated as 0 for accumulation purposes.
        The result replaces the column values.

        Args:
            column: Column name.

        Returns:
            A new DataTable with cumulative sum column.
        """
        result = self.copy()
        vals = list(self._data[column])
        out = []
        total = 0
        for v in vals:
            if isinstance(v, (int, float)):
                total += v
            out.append(total)
        result.set_column(column, out)
        return result

    def cummin(self, column: str) -> DataTable:
        """Compute cumulative minimum of a column.

        Args:
            column: Column name.

        Returns:
            A new DataTable with cumulative min column.
        """
        result = self.copy()
        vals = self._data[column]
        out = []
        cur = None
        for v in vals:
            if v is not None and (cur is None or v < cur):
                cur = v
            out.append(cur)
        result.set_column(column, out)
        return result

    def cummax(self, column: str) -> DataTable:
        """Compute cumulative maximum of a column.

        Args:
            column: Column name.

        Returns:
            A new DataTable with cumulative max column.
        """
        result = self.copy()
        vals = self._data[column]
        out = []
        cur = None
        for v in vals:
            if v is not None and (cur is None or v > cur):
                cur = v
            out.append(cur)
        result.set_column(column, out)
        return result

    def pct_change(self, column: str) -> DataTable:
        """Compute the percentage change between consecutive elements.

        The first row becomes None. Formula: (cur - prev) / prev.

        Args:
            column: Column name.

        Returns:
            A new DataTable with pct_change column.
        """
        result = self.copy()
        vals = self._data[column]
        out: list[Any] = [None]
        for i in range(1, len(vals)):
            prev, cur = vals[i - 1], vals[i]
            if prev is not None and cur is not None and isinstance(prev, (int, float)) and isinstance(cur, (int, float)) and prev != 0:
                out.append((cur - prev) / prev)
            else:
                out.append(None)
        result.set_column(column, out)
        return result

    def rank(self, column: str, method: str = "average") -> DataTable:
        """Rank values in a column (ties receive average rank by default).

        Args:
            column: Column name.
            method: Ranking method - 'average' (default) for mean rank of ties,
                'min' for minimum rank of ties.

        Returns:
            A new DataTable with rank column.
        """
        vals = self._data[column]
        non_null = [(v, i) for i, v in enumerate(vals) if v is not None]
        non_null.sort(key=lambda x: (x[0], x[1]))
        ranks = [None] * len(vals)
        n = len(non_null)
        i = 0
        while i < n:
            j = i
            while j < n and non_null[j][0] == non_null[i][0]:
                j += 1
            avg_rank = (i + 1 + j) / 2.0 if method == "average" else float(i + 1)
            for k in range(i, j):
                ranks[non_null[k][1]] = avg_rank
            i = j
        result = self.copy()
        result.set_column(column, ranks)
        return result

    def shift(self, column: str, periods: int = 1) -> DataTable:
        """Shift a column's values forward or backward.

        Positive periods shift forward (None fills the start).
        Negative periods shift backward (None fills the end).

        Args:
            column: Column name.
            periods: Number of positions to shift (default 1).

        Returns:
            A new DataTable with shifted column.
        """
        result = self.copy()
        vals = self._data[column]
        if periods >= 0:
            shifted = [None] * periods + vals[:-periods]
        else:
            shifted = vals[-periods:] + [None] * (-periods)
        result.set_column(column, shifted)
        return result

    def diff(self, column: str, periods: int = 1) -> DataTable:
        """Compute the difference between a value and a prior value.

        The first `periods` rows become None.

        Args:
            column: Column name.
            periods: Lag to subtract (default 1).

        Returns:
            A new DataTable with diff column.
        """
        result = self.copy()
        vals = self._data[column]
        out: list[Any] = [None] * periods
        for i in range(periods, len(vals)):
            prev, cur = vals[i - periods], vals[i]
            if prev is not None and cur is not None and isinstance(prev, (int, float)) and isinstance(cur, (int, float)):
                out.append(cur - prev)
            else:
                out.append(None)
        result.set_column(column, out)
        return result

    def rolling(self, column: str, window: int, func: Callable[[list[Any]], Any]) -> DataTable:
        """Apply a rolling window function to a column.

        The function receives a list of numeric values in the current window
        and should return a single aggregated value.

        Args:
            column: Column name.
            window: Window size (number of rows).
            func: Aggregation function to apply to each window.

        Returns:
            A new DataTable with rolling-window values.
        """
        result = self.copy()
        vals = self._data[column]
        out: list[Any] = []
        for i in range(len(vals)):
            start = max(0, i - window + 1)
            chunk = [v for v in vals[start:i + 1] if v is not None and isinstance(v, (int, float))]
            if chunk:
                try:
                    out.append(func(chunk))
                except Exception:
                    out.append(None)
            else:
                out.append(None)
        result.set_column(column, out)
        return result

    def fillna(self, column: str | None = None, value: Any = None, strategy: str | None = None) -> DataTable:
        """Fill null values in a column with a constant or computed strategy.

        Args:
            column: Column name (or None for all columns).
            value: Constant value to fill nulls with.
            strategy: Strategy - 'mean', 'median', 'mode', 'ffill', 'bfill'.

        Returns:
            A new DataTable with nulls filled.
        """
        cols = [column] if column else self.columns
        from pipeline.clean.cleaners import fill_nulls
        return fill_nulls(self, value=value, strategy=strategy, columns=cols)

    def dropna(self, columns: list[str] | None = None, how: str = "any") -> DataTable:
        """Drop rows with null values in specified columns.

        Args:
            columns: Columns to check for nulls (None = all columns).
            how: 'any' drops rows with any null; 'all' drops rows where all are null.

        Returns:
            A new DataTable with null rows removed.
        """
        from pipeline.clean.cleaners import drop_nulls
        return drop_nulls(self, columns=columns, how=how)

    def is_in(self, column: str, values: list[Any]) -> DataTable:
        """Filter rows where column value is in the given list.

        Args:
            column: Column name.
            values: List of allowed values.

        Returns:
            A new DataTable with matching rows.
        """
        return self.filter(lambda r: r[column] in values)

    def between(self, column: str, low: Any, high: Any) -> DataTable:
        """Filter rows where column value is between low and high (inclusive).

        Args:
            column: Column name.
            low: Lower bound (inclusive).
            high: Upper bound (inclusive).

        Returns:
            A new DataTable with rows where low <= value <= high.
        """
        return self.filter(lambda r: r[column] is not None and low <= r[column] <= high)

    def drop_duplicates(self, column: str | None = None) -> DataTable:
        """Drop duplicate rows, optionally checking only one column.

        Args:
            column: If specified, only check this column for duplicates.
                If None, check all columns.

        Returns:
            A new DataTable with duplicates removed (first occurrence kept).
        """
        if column is None:
            seen: set[tuple] = set()
            keep: list[int] = []
            for i, row in enumerate(self.iter_rows()):
                key = tuple(row[c] for c in self.columns)
                if key not in seen:
                    seen.add(key)
                    keep.append(i)
        else:
            seen_vals: set[Any] = set()
            keep = []
            for i in range(self._nrows):
                v = self._data[column][i]
                if v not in seen_vals:
                    seen_vals.add(v)
                    keep.append(i)
        result = {}
        for c in self.columns:
            result[c] = [self._data[c][i] for i in keep]
        return DataTable(data=result)

    def unique(self, column: str) -> list[Any]:
        """Return unique values from a column, preserving first-occurrence order.

        Args:
            column: Column name.

        Returns:
            List of unique values in order of first appearance.
        """
        seen: list[Any] = []
        for v in self._data[column]:
            if v not in seen:
                seen.append(v)
        return seen

    def value_counts(self, column: str) -> dict[Any, int]:
        """Count occurrences of each unique value in a column.

        Args:
            column: Column name.

        Returns:
            Dict of value -> count, sorted descending by count.
        """
        counts: dict[Any, int] = {}
        for v in self._data[column]:
            counts[v] = counts.get(v, 0) + 1
        return dict(sorted(counts.items(), key=lambda x: -x[1]))

    def astype(self, column: str, dtype: DataType) -> DataTable:
        """Cast a column to a specified data type.

        Args:
            column: Column name.
            dtype: Target DataType enum value.

        Returns:
            A new DataTable with coerced column values.
        """
        result = self.copy()
        coerced = [coerce_value(v, dtype) for v in self._data[column]]
        result.set_column(column, coerced)
        return result

    def sum_col(self, column: str) -> float:
        """Compute the sum of numeric values in a column.

        Non-numeric and None values are ignored.

        Args:
            column: Column name.

        Returns:
            Sum of numeric values, or 0.0 if none.
        """
        numeric = [v for v in self._data[column] if isinstance(v, (int, float))]
        return sum(numeric)

    def mean_col(self, column: str) -> float:
        """Compute the mean of numeric values in a column.

        Args:
            column: Column name.

        Returns:
            Arithmetic mean, or 0.0 if no numeric values.
        """
        numeric = [v for v in self._data[column] if isinstance(v, (int, float))]
        return statistics.mean(numeric) if numeric else 0.0

    def min_col(self, column: str) -> Any:
        """Find the minimum value in a column.

        None values are ignored.

        Args:
            column: Column name.

        Returns:
            Minimum value, or None if column is all nulls.
        """
        non_null = [v for v in self._data[column] if v is not None]
        return min(non_null) if non_null else None

    def max_col(self, column: str) -> Any:
        """Find the maximum value in a column.

        None values are ignored.

        Args:
            column: Column name.

        Returns:
            Maximum value, or None if column is all nulls.
        """
        non_null = [v for v in self._data[column] if v is not None]
        return max(non_null) if non_null else None

    def median_col(self, column: str) -> float:
        """Compute the median of numeric values in a column.

        Args:
            column: Column name.

        Returns:
            Median, or 0.0 if no numeric values.
        """
        numeric = [v for v in self._data[column] if isinstance(v, (int, float))]
        return statistics.median(numeric) if numeric else 0.0

    def std_col(self, column: str) -> float:
        """Compute the sample standard deviation of a numeric column.

        Args:
            column: Column name.

        Returns:
            Standard deviation, or 0.0 if fewer than 2 values.
        """
        numeric = [v for v in self._data[column] if isinstance(v, (int, float))]
        return statistics.stdev(numeric) if len(numeric) > 1 else 0.0

    def idxmax(self, column: str) -> int:
        """Return the index (row number) of the maximum value.

        None values are skipped. If multiple rows have the same max,
        the first occurrence is returned.

        Args:
            column: Column name.

        Returns:
            Row index of the maximum value, or -1 if all null.
        """
        vals = self._data[column]
        max_val = None
        max_idx = -1
        for i, v in enumerate(vals):
            if v is not None and (max_val is None or v > max_val):
                max_val = v
                max_idx = i
        return max_idx

    def idxmin(self, column: str) -> int:
        """Return the index (row number) of the minimum value.

        None values are skipped.

        Args:
            column: Column name.

        Returns:
            Row index of the minimum value, or -1 if all null.
        """
        vals = self._data[column]
        min_val = None
        min_idx = -1
        for i, v in enumerate(vals):
            if v is not None and (min_val is None or v < min_val):
                min_val = v
                min_idx = i
        return min_idx

    def nlargest(self, column: str, n: int = 5) -> DataTable:
        """Return the rows with the n largest values in a column.

        Args:
            column: Column name.
            n: Number of rows to return.

        Returns:
            A new DataTable sorted descending by the column, limited to n rows.
        """
        sorted_dt = self.sort(column, ascending=False)
        return sorted_dt.head(n)

    def nsmallest(self, column: str, n: int = 5) -> DataTable:
        """Return the rows with the n smallest values in a column.

        Args:
            column: Column name.
            n: Number of rows to return.

        Returns:
            A new DataTable sorted ascending by the column, limited to n rows.
        """
        sorted_dt = self.sort(column, ascending=True)
        return sorted_dt.head(n)

    def corr(self, col1: str, col2: str) -> float:
        """Compute the Pearson correlation coefficient between two columns.

        Only pairs where both values are non-null and numeric are considered.

        Args:
            col1: First column name.
            col2: Second column name.

        Returns:
            Pearson r value, or 0.0 if too few paired values.
        """
        v1 = self._data[col1]
        v2 = self._data[col2]
        pairs = [(a, b) for a, b in zip(v1, v2) if a is not None and b is not None and isinstance(a, (int, float)) and isinstance(b, (int, float))]
        if len(pairs) < 2:
            return 0.0
        n = len(pairs)
        x_vals = [p[0] for p in pairs]
        y_vals = [p[1] for p in pairs]
        mx = statistics.mean(x_vals)
        my = statistics.mean(y_vals)
        num = sum((xi - mx) * (yi - my) for xi, yi in zip(x_vals, y_vals))
        denom = math.sqrt(sum((xi - mx) ** 2 for xi in x_vals)) * math.sqrt(sum((yi - my) ** 2 for yi in y_vals))
        return num / denom if denom else 0.0

    def isnull(self, column: str) -> list[bool]:
        """Return a boolean list indicating null values in a column.

        Args:
            column: Column name.

        Returns:
            List of True/False, True where value is None.
        """
        return [v is None for v in self._data[column]]

    def notnull(self, column: str) -> list[bool]:
        """Return a boolean list indicating non-null values in a column.

        Args:
            column: Column name.

        Returns:
            List of True/False, True where value is not None.
        """
        return [v is not None for v in self._data[column]]

    def describe(self) -> DataTable:
        """Compute summary statistics for all columns.

        Returns a new DataTable with columns: column, count, nulls, mean,
        std, min, max, median (numeric columns only).

        Returns:
            A DataTable of summary statistics.
        """
        rows = []
        for col in self.columns:
            vals = self._data[col]
            numeric = [v for v in vals if isinstance(v, (int, float))]
            row = {"column": col, "count": len(vals), "nulls": vals.count(None)}
            if numeric:
                row["mean"] = statistics.mean(numeric)
                row["std"] = statistics.stdev(numeric) if len(numeric) > 1 else 0.0
                row["min"] = min(numeric)
                row["max"] = max(numeric)
                row["median"] = statistics.median(numeric)
            rows.append(row)
        return DataTable(data={k: [r[k] for r in rows] for k in rows[0].keys()})

    def rename_columns(self, mapping: dict[str, str]) -> DataTable:
        """Rename multiple columns at once using a mapping dict.

        Args:
            mapping: Dict of old_name -> new_name.

        Returns:
            A new DataTable with renamed columns.
        """
        result = self.copy()
        for old, new in mapping.items():
            result.rename_column(old, new)
        return result

    def rename(self, old_name: str, new_name: str) -> DataTable:
        """Rename a single column.

        Args:
            old_name: Current column name.
            new_name: Desired new column name.

        Returns:
            A new DataTable with the renamed column.
        """
        return self.rename_columns({old_name: new_name})

    def to_csv(self) -> str:
        """Serialize the table to CSV format.

        Returns:
            CSV string with header row and data rows.
        """
        buf = io.StringIO()
        writer = csv.writer(buf)
        writer.writerow(self.columns)
        for row in self.iter_rows():
            writer.writerow([row[c] for c in self.columns])
        return buf.getvalue()

    def to_json(self, orient: str = "records") -> str:
        """Serialize the table to a JSON string.

        Args:
            orient: 'records' (default) for list of dicts, 'columns' for
                dict of columns.

        Returns:
            JSON string.
        """
        rows = self.iter_rows()
        if orient == "records":
            return json.dumps(rows, default=str, indent=2)
        elif orient == "columns":
            return json.dumps({c: self._data[c] for c in self.columns}, default=str, indent=2)
        return json.dumps(rows, default=str)

    def to_markdown(self) -> str:
        """Serialize the table to a Markdown table string.

        Only the first 20 rows are included to keep output manageable;
        additional rows are indicated.

        Returns:
            Markdown table string.
        """
        lines = ["| " + " | ".join(self.columns) + " |"]
        lines.append("| " + " | ".join("---" for _ in self.columns) + " |")
        for i in range(min(self._nrows, 20)):
            lines.append("| " + " | ".join(str(self._data[c][i]) for c in self.columns) + " |")
        if self._nrows > 20:
            lines.append(f"| *... {self._nrows - 20} more rows* |")
        return "\n".join(lines)

    def pivot(self, index: str, columns: str, values: str, aggfunc: str = "sum") -> DataTable:
        """Create a pivot table from the current data.

        Args:
            index: Column to use as row labels.
            columns: Column to use as column labels (values become column names).
            values: Column to aggregate.
            aggfunc: Aggregation function ('sum', 'mean', 'count', 'min', 'max').

        Returns:
            A new pivoted DataTable.
        """
        from pipeline.analytics.aggregations import pivot_table
        return pivot_table(self, index, columns, values, aggfunc)

    def melt(self, id_vars: list[str], value_vars: list[str] | None = None, var_name: str = "variable", value_name: str = "value") -> DataTable:
        """Unpivot a table from wide to long format.

        Args:
            id_vars: Columns to keep as identifier variables.
            value_vars: Columns to unpivot (None = all non-id columns).
            var_name: Name for the variable column (default 'variable').
            value_name: Name for the value column (default 'value').

        Returns:
            A new molten (long-format) DataTable.
        """
        if value_vars is None:
            value_vars = [c for c in self.columns if c not in id_vars]
        result: dict[str, list[Any]] = {**{v: [] for v in id_vars}, var_name: [], value_name: []}
        for row in self.iter_rows():
            for vv in value_vars:
                for iv in id_vars:
                    result[iv].append(row[iv])
                result[var_name].append(vv)
                result[value_name].append(row[vv])
        return DataTable(data=result)

    def concat(self, other: DataTable) -> DataTable:
        """Concatenate another table vertically (row-wise).

        Columns present in only one table are filled with None.

        Args:
            other: DataTable to append.

        Returns:
            A new DataTable with rows from both tables.
        """
        if not self.columns:
            return other.copy()
        if not other.columns:
            return self.copy()
        common = [c for c in self.columns if c in other.columns]
        result: dict[str, list[Any]] = {c: self._data[c] + other._data[c] for c in common}
        for c in self.columns:
            if c not in common:
                result[c] = self._data[c] + [None] * other._nrows
        for c in other.columns:
            if c not in common:
                result[c] = [None] * self._nrows + other._data[c]
        return DataTable(data=result)

    def merge(self, other: DataTable, on: str | list[str], how: str = "inner") -> DataTable:
        """Merge two tables using SQL-like join semantics.

        Args:
            other: The right-side DataTable to join with.
            on: Column name(s) to join on.
            how: Join type - 'inner' (default), 'left', 'outer'.

        Returns:
            A new merged DataTable.
        """
        from pipeline.sql import join_tables
        return join_tables(self, other, on, how=how)

    def query(self, sql: str) -> DataTable:
        """Query the table using SQL via an in-memory SQLite engine.

        The table is accessible as '_data' in the SQL query.

        Args:
            sql: SQL SELECT query string.

        Returns:
            A new DataTable with query results.
        """
        from pipeline.sql import query_dataframe
        return query_dataframe(self, sql)

    def pipe(self, func: Callable[[DataTable], DataTable], *args: Any, **kwargs: Any) -> DataTable:
        """Apply a callable to the table, enabling method chaining.

        Args:
            func: Callable that takes a DataTable as first argument.
            *args: Additional positional args passed to func.
            **kwargs: Additional keyword args passed to func.

        Returns:
            Result of func(self, *args, **kwargs).
        """
        return func(self, *args, **kwargs)

    def __getitem__(self, key: str | int | slice) -> Any:
        """Access columns by name (str), rows by index (int), or sub-tables by slice.

        Args:
            key: Column name (str), row index (int), or row slice.

        Returns:
            Column values list, row dict, or sub-DataTable.
        """
        if isinstance(key, str):
            return self._data[key]
        elif isinstance(key, int):
            row = {}
            for c in self.columns:
                row[c] = self._data[c][key]
            return row
        elif isinstance(key, slice):
            start, stop, step = key.indices(self._nrows)
            result = {}
            for c in self.columns:
                result[c] = self._data[c][start:stop:step]
            return DataTable(data=result)
        raise TypeError(f"Unsupported key type: {type(key)}")

    def __len__(self) -> int:
        """Return the number of rows."""
        return self._nrows

    def __repr__(self) -> str:
        """Return a string representation showing the first 10 rows."""
        if self._nrows == 0:
            return "DataTable(0 rows)"
        lines = []
        header = " | ".join(self.columns)
        lines.append(header)
        lines.append("-" * len(header))
        for i in range(min(self._nrows, 10)):
            row = " | ".join(str(self._data[c][i]) for c in self.columns)
            lines.append(row)
        if self._nrows > 10:
            lines.append(f"... ({self._nrows - 10} more rows)")
        return "\n".join(lines)


def _sort_key(val: Any) -> tuple[bool, Any]:
    if val is None:
        return (1, "")
    return (0, val)
