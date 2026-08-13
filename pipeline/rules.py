from __future__ import annotations

"""Rule-based validation framework for ``DataTable`` objects.

Defines ``ValidationRule`` subclasses (``NotNull``, ``Unique``,
``Range``, ``Regex``, ``Custom``) along with ``RuleResult`` and
``RuleReport`` containers, plus ``validate`` / ``validate_from_config``
convenience functions.
"""

from typing import Any

from pipeline.core.datatable import DataTable


class RuleResult:
    """Outcome of a single validation rule check."""

    def __init__(self, rule: str, passed: bool, errors: list[dict[str, Any]] | None = None):
        """Initialize a rule result.

        Args:
            rule: Human-readable name of the rule.
            passed: Whether the rule passed validation.
            errors: Optional list of error detail dicts.
        """
        self.rule = rule
        self.passed = passed
        self.errors = errors or []

    def to_dict(self) -> dict[str, Any]:
        """Serialize to a dictionary.

        Returns:
            Dict with keys ``rule``, ``passed``, and ``errors``.
        """
        return {"rule": self.rule, "passed": self.passed, "errors": self.errors}


class RuleReport:
    """Aggregated results from a set of validation rules."""

    def __init__(self, rules: list[RuleResult]):
        """Initialize a report from a list of rule results.

        Args:
            rules: Sequence of ``RuleResult`` objects.
        """
        self.rules = rules

    @property
    def passed(self) -> bool:
        """``True`` if every rule passed."""
        return all(r.passed for r in self.rules)

    @property
    def total(self) -> int:
        """Total number of rules executed."""
        return len(self.rules)

    @property
    def failures(self) -> int:
        """Number of rules that failed."""
        return sum(1 for r in self.rules if not r.passed)

    def to_dict(self) -> dict[str, Any]:
        """Serialize the entire report to a dictionary.

        Returns:
            Dict with keys ``passed``, ``total``, ``failures``, and ``rules``.
        """
        return {
            "passed": self.passed,
            "total": self.total,
            "failures": self.failures,
            "rules": [r.to_dict() for r in self.rules],
        }


class ValidationRule:
    """Abstract base for a single validation rule."""

    def check(self, table: DataTable) -> RuleResult:
        """Run validation against a table.

        Args:
            table: The ``DataTable`` to validate.

        Returns:
            A ``RuleResult`` indicating pass/fail and any errors.
        """
        raise NotImplementedError


class NotNull(ValidationRule):
    """Check that specified columns contain no null values."""

    def __init__(self, columns: list[str] | str):
        self.columns = [columns] if isinstance(columns, str) else columns

    def check(self, table: DataTable) -> RuleResult:
        """Check that no null values exist in the configured columns.

        Args:
            table: The ``DataTable`` to validate.

        Returns:
            A ``RuleResult`` with errors for each null or missing column.
        """
        errors = []
        for col in self.columns:
            if col not in table.columns:
                errors.append({"column": col, "error": "Column not found"})
                continue
            for i, v in enumerate(table.get_column(col)):
                if v is None:
                    errors.append({"column": col, "row": i, "error": "Null value found"})
        return RuleResult(f"NotNull({', '.join(self.columns)})", passed=len(errors) == 0, errors=errors)


class Unique(ValidationRule):
    """Check that combinations of specified columns contain no duplicates."""

    def __init__(self, columns: list[str] | str):
        self.columns = [columns] if isinstance(columns, str) else columns

    def check(self, table: DataTable) -> RuleResult:
        """Check that no duplicate row-key combinations exist.

        Args:
            table: The ``DataTable`` to validate.

        Returns:
            A ``RuleResult`` with errors for each duplicate found.
        """
        errors = []
        seen: dict[tuple, list[int]] = {}
        for idx, row in enumerate(table.iter_rows()):
            key = tuple(row[c] for c in self.columns if c in row)
            if key in seen:
                if len(seen[key]) == 1:
                    errors.append({"row": seen[key][0], "columns": self.columns, "error": "Duplicate found"})
                errors.append({"row": idx, "columns": self.columns, "error": "Duplicate found"})
            else:
                seen[key] = [idx]
        return RuleResult(f"Unique({', '.join(self.columns)})", passed=len(errors) == 0, errors=errors)


class Range(ValidationRule):
    """Check that numeric values in a column fall within ``[min_val, max_val]``."""

    def __init__(self, column: str, min_val: float | None = None, max_val: float | None = None):
        self.column = column
        self.min_val = min_val
        self.max_val = max_val

    def check(self, table: DataTable) -> RuleResult:
        """Check that numeric values are within the configured bounds.

        Args:
            table: The ``DataTable`` to validate.

        Returns:
            A ``RuleResult`` with errors for out-of-range or missing columns.
        """
        errors = []
        if self.column not in table.columns:
            return RuleResult(f"Range({self.column})", passed=False, errors=[{"error": f"Column '{self.column}' not found"}])
        for i, v in enumerate(table.get_column(self.column)):
            if v is None:
                continue
            if not isinstance(v, (int, float)):
                continue
            if self.min_val is not None and v < self.min_val:
                errors.append({"column": self.column, "row": i, "value": v, "error": f"Below minimum {self.min_val}"})
            if self.max_val is not None and v > self.max_val:
                errors.append({"column": self.column, "row": i, "value": v, "error": f"Above maximum {self.max_val}"})
        return RuleResult(f"Range({self.column})", passed=len(errors) == 0, errors=errors)


class Regex(ValidationRule):
    """Check that all values in a column match a regular expression pattern."""

    def __init__(self, column: str, pattern: str):
        self.column = column
        import re
        self._re = re.compile(pattern)

    def check(self, table: DataTable) -> RuleResult:
        """Check that all values match the compiled regex pattern.

        Args:
            table: The ``DataTable`` to validate.

        Returns:
            A ``RuleResult`` with errors for pattern mismatches or missing columns.
        """
        errors = []
        if self.column not in table.columns:
            return RuleResult(f"Regex({self.column})", passed=False, errors=[{"error": f"Column '{self.column}' not found"}])
        for i, v in enumerate(table.get_column(self.column)):
            if v is not None and not self._re.match(str(v)):
                errors.append({"column": self.column, "row": i, "value": v, "error": "Pattern mismatch"})
        return RuleResult(f"Regex({self.column})", passed=len(errors) == 0, errors=errors)


class Custom(ValidationRule):
    """Wrap an arbitrary callable as a validation rule."""

    def __init__(self, name: str, func):
        self._name = name
        self._func = func

    def check(self, table: DataTable) -> RuleResult:
        """Run the user-supplied function and interpret its return value.

        Args:
            table: The ``DataTable`` to validate.

        Returns:
            A ``RuleResult`` derived from the function's return value or
            a failed result if an exception is raised.
        """
        try:
            result = self._func(table)
            if isinstance(result, bool):
                return RuleResult(self._name, passed=result)
            if isinstance(result, RuleResult):
                return result
            return RuleResult(self._name, passed=bool(result))
        except Exception as e:
            return RuleResult(self._name, passed=False, errors=[{"error": str(e)}])


def validate(table: DataTable, rules: list[ValidationRule]) -> RuleReport:
    """Run a list of validation rules against a table.

    Args:
        table: The ``DataTable`` to validate.
        rules: Sequence of ``ValidationRule`` instances.

    Returns:
        An aggregated ``RuleReport``.
    """
    results = [r.check(table) for r in rules]
    return RuleReport(results)


def validate_from_config(table: DataTable, config: dict[str, Any]) -> RuleReport:
    """Build and run validation rules from a configuration dictionary.

    Supported config keys: ``not_null``, ``unique``, ``range``, ``regex``.

    Args:
        table: The ``DataTable`` to validate.
        config: Dictionary mapping rule types to their parameters.

    Returns:
        An aggregated ``RuleReport``.
    """
    rules: list[ValidationRule] = []
    for rule_type, params in config.items():
        if rule_type == "not_null":
            rules.append(NotNull(params))
        elif rule_type == "unique":
            rules.append(Unique(params))
        elif rule_type == "range":
            for entry in params:
                rules.append(Range(**entry))
        elif rule_type == "regex":
            for entry in params:
                rules.append(Regex(entry["column"], entry["pattern"]))
    return validate(table, rules)
