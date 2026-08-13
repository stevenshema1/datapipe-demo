"""Constraint definitions for data validation.

Provides abstract and concrete constraint classes that check
individual columns of a DataTable for rule violations.
"""

from __future__ import annotations

from abc import ABC, abstractmethod
from typing import Any

from pipeline.core.datatable import DataTable


class Constraint(ABC):
    """Abstract base class for all column constraints.

    Subclasses must implement the ``check`` method to evaluate
    a rule against a DataTable and return a list of violation
    messages.
    """
    def __init__(self, column: str):
        self.column = column

    @abstractmethod
    def check(self, table: DataTable) -> list[str]:
        """Evaluate the constraint on the given table.

        Args:
            table: The DataTable to validate.

        Returns:
            A list of human-readable violation messages (empty if none).
        """


class NotNullConstraint(Constraint):
    """Constraint that rejects null values in the target column."""

    def check(self, table: DataTable) -> list[str]:
        col_data = table.get_column(self.column)
        violations = []
        for i, v in enumerate(col_data):
            if v is None:
                violations.append(f"Row {i}: '{self.column}' is null")
        return violations


class UniqueConstraint(Constraint):
    """Constraint that flags duplicate non-null values in the target column."""
    def check(self, table: DataTable) -> list[str]:
        col_data = table.get_column(self.column)
        seen: set[Any] = set()
        violations = []
        for i, v in enumerate(col_data):
            if v is not None:
                if v in seen:
                    violations.append(f"Row {i}: duplicate value '{v}' in '{self.column}'")
                seen.add(v)
        return violations


class RangeConstraint(Constraint):
    """Constraint that checks numeric values fall within a specified range.

    Only applies to integer or float values; nulls and non-numeric
    values are silently skipped.
    """

    def __init__(self, column: str, min_val: float | None = None, max_val: float | None = None):
        super().__init__(column)
        self.min_val = min_val
        self.max_val = max_val

    def check(self, table: DataTable) -> list[str]:
        col_data = table.get_column(self.column)
        violations = []
        for i, v in enumerate(col_data):
            if v is None:
                continue
            if isinstance(v, (int, float)):
                if self.min_val is not None and v < self.min_val:
                    violations.append(f"Row {i}: '{self.column}' = {v} < {self.min_val}")
                if self.max_val is not None and v > self.max_val:
                    violations.append(f"Row {i}: '{self.column}' = {v} > {self.max_val}")
        return violations


def check_constraints(table: DataTable, constraints: list[Constraint]) -> dict[str, list[str]]:
    """Run a list of constraints against a table and collect violations.

    Args:
        table: The DataTable to validate.
        constraints: One or more Constraint instances to evaluate.

    Returns:
        A dict mapping column names to lists of violation messages.
        Columns with no violations are omitted from the result.
    """
    results: dict[str, list[str]] = {}
    for c in constraints:
        violations = c.check(table)
        if violations:
            results[c.column] = violations
    return results
