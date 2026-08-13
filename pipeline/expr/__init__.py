"""Expression parser and evaluator for row-level computations on DataTable.

Provides the Expression class for parsing and evaluating simple
arithmetic/logic expressions, plus utility functions to apply
expressions across entire tables.
"""

from __future__ import annotations

import operator
import re
from typing import Any

from pipeline.core.datatable import DataTable


class ExpressionError(Exception):
    """Raised when an expression cannot be parsed or evaluated."""


class Expression:
    """Parse and evaluate a simple expression against a data row.

    Supports arithmetic (+, -, *, /), comparison (==, !=, <, >, <=, >=),
    logical (&&, ||), parentheses, numeric/string/boolean literals, and
    column references.
    """

    def __init__(self, expr: str):
        """Initialize the expression parser.

        Args:
            expr: The expression string to parse and compile.
        """
        self.expr = expr.strip()
        self._parsed = self._tokenize()

    def _tokenize(self) -> list[str]:
        tokens: list[str] = []
        current = ""
        multi_char_ops = {"&&", "||", "==", "!=", ">=", "<="}
        single_char_ops = set("+-*/()<>,%")
        i = 0
        while i < len(self.expr):
            c = self.expr[i]
            if c in " \t":
                if current:
                    tokens.append(current)
                    current = ""
                i += 1
                continue
            peek = self.expr[i : i + 2] if i + 1 < len(self.expr) else ""
            if peek in multi_char_ops:
                if current:
                    tokens.append(current)
                    current = ""
                tokens.append(peek)
                i += 2
                continue
            if c in single_char_ops:
                if current:
                    tokens.append(current)
                    current = ""
                tokens.append(c)
                i += 1
                continue
            if c in "=&|!":
                if current:
                    tokens.append(current)
                    current = ""
                tokens.append(c)
                i += 1
                continue
            current += c
            i += 1
        if current:
            tokens.append(current)
        return tokens

    def evaluate(self, row: dict[str, Any]) -> Any:
        """Evaluate the expression against a row of data.

        Args:
            row: Dictionary mapping column names to values.

        Returns:
            The computed result (type depends on the expression).

        Raises:
            ExpressionError: On unknown operators or malformed input.
        """
        tokens = self._parsed
        if not tokens:
            return None
        return self._eval_expr(tokens, row)

    def _eval_expr(self, tokens: list[str], row: dict[str, Any]) -> Any:
        ops = {
            "+": operator.add,
            "-": operator.sub,
            "*": operator.mul,
            "/": operator.truediv,
            "==": operator.eq,
            "!=": operator.ne,
            "<": operator.lt,
            ">": operator.gt,
            "<=": operator.le,
            ">=": operator.ge,
        }
        prec = {"||": 1, "&&": 2, "==": 3, "!=": 3, "<": 4, ">": 4, "<=": 4, ">=": 4, "+": 5, "-": 5, "*": 6, "/": 6}

        def apply(op: str, a: Any, b: Any) -> Any:
            if op == "&&":
                return bool(a) and bool(b)
            if op == "||":
                return bool(a) or bool(b)
            if op in ops:
                if op == "/" and b == 0:
                    return float("inf")
                return ops[op](a, b)
            raise ExpressionError(f"Unknown operator: {op}")

        values: list[Any] = []
        operators: list[str] = []

        def apply_top() -> None:
            if len(values) < 2 or not operators:
                return
            b = values.pop()
            a = values.pop()
            op = operators.pop()
            values.append(apply(op, a, b))

        i = 0
        while i < len(tokens):
            tok = tokens[i]
            if tok == "(":
                depth = 1
                j = i + 1
                while j < len(tokens) and depth > 0:
                    if tokens[j] == "(":
                        depth += 1
                    elif tokens[j] == ")":
                        depth -= 1
                    j += 1
                sub = self._eval_expr(tokens[i + 1 : j - 1], row)
                values.append(sub)
                i = j
                continue
            elif tok == ")":
                apply_top()
                i += 1
            elif tok in prec:
                while operators and operators[-1] != "(" and prec.get(operators[-1], 0) >= prec[tok]:
                    apply_top()
                operators.append(tok)
                i += 1
            elif tok == ",":
                apply_top()
                i += 1
            else:
                values.append(self._resolve(tok, row))
                i += 1
        while operators:
            apply_top()
        return values[0] if values else None

    def _resolve(self, token: str, row: dict[str, Any]) -> Any:
        if token.isdigit():
            return int(token)
        try:
            return float(token)
        except ValueError:
            pass
        lower = token.lower()
        if lower == "true":
            return True
        if lower == "false":
            return False
        if lower == "none" or lower == "null":
            return None
        if token.startswith("'") and token.endswith("'"):
            return token[1:-1]
        if token.startswith('"') and token.endswith('"'):
            return token[1:-1]
        if token in row:
            return row[token]
        return token


def evaluate_expression(table: DataTable, expression: str, new_column: str | None = None) -> DataTable:
    """Evaluate a string expression against every row of a DataTable.

    Results can be stored in a new column or replace the table with a
    "result" column alongside the original data.

    Args:
        table: The source DataTable.
        expression: Expression string to evaluate per row.
        new_column: If provided, append results as a new column with this name.

    Returns:
        A new DataTable with the computed column(s).
    """
    expr = Expression(expression)
    result = table.copy()
    computed: list[Any] = []
    for row in table.iter_rows():
        try:
            computed.append(expr.evaluate(row))
        except (ExpressionError, ZeroDivisionError, TypeError, ValueError):
            computed.append(None)
    if new_column:
        result.add_column(new_column, computed)
    else:
        result = DataTable(
            data={"result": computed, **{col: table.get_column(col) for col in table.columns}}
        )
    return result


def filter_expression(table: DataTable, expression: str) -> DataTable:
    """Filter rows in a DataTable using a boolean expression.

    Only rows for which the expression evaluates to a truthy value
    are kept.

    Args:
        table: The source DataTable.
        expression: Boolean expression string.

    Returns:
        A new DataTable containing only matching rows.
    """
    expr = Expression(expression)
    keep_indices: list[int] = []
    for i, row in enumerate(table.iter_rows()):
        try:
            result = expr.evaluate(row)
            if result:
                keep_indices.append(i)
        except (ExpressionError, ZeroDivisionError, TypeError, ValueError):
            pass
    data: dict[str, list[Any]] = {col: [] for col in table.columns}
    for idx in keep_indices:
        for col in table.columns:
            data[col].append(table.get_column(col)[idx])
    return DataTable(data=data)
