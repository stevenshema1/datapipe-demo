"""SQL-based query operations on DataTable objects.

Provides functions to run SQL queries, join tables, deduplicate, and
filter data using SQLite as an in-memory engine.
"""

from __future__ import annotations

import sqlite3
from typing import Any

from pipeline.core.datatable import DataTable


def query_dataframe(table: DataTable, sql: str) -> DataTable:
    """Run a SQL query against a DataTable loaded into an in-memory SQLite database.

    Args:
        table: The source DataTable to query.
        sql: A valid SQL SELECT statement.

    Returns:
        A new DataTable containing the query results.
    """
    conn = sqlite3.connect(":memory:")
    conn.row_factory = sqlite3.Row
    try:
        _load_table(conn, table)
        cursor = conn.execute(sql)
        rows = cursor.fetchall()
        if not rows:
            return DataTable()
        columns = [desc[0] for desc in cursor.description]
        data: dict[str, list[Any]] = {col: [] for col in columns}
        for row in rows:
            for col in columns:
                data[col].append(row[col])
        return DataTable(data=data)
    finally:
        conn.close()


def _load_table(conn: sqlite3.Connection, table: DataTable, table_name: str = "_data") -> str:
    cols = table.columns
    if not cols:
        create_sql = f'CREATE TABLE "{table_name}" (_dummy INTEGER)'
        conn.execute(create_sql)
        return table_name
    col_defs = []
    for col in cols:
        col_data = table.get_column(col)
        sample = next((v for v in col_data if v is not None), None)
        if isinstance(sample, int):
            col_defs.append(f'"{col}" INTEGER')
        elif isinstance(sample, float):
            col_defs.append(f'"{col}" REAL')
        elif isinstance(sample, bool):
            col_defs.append(f'"{col}" INTEGER')
        else:
            col_defs.append(f'"{col}" TEXT')
    create_sql = f'CREATE TABLE "{table_name}" ({", ".join(col_defs)})'
    conn.execute(create_sql)
    placeholders = ", ".join("?" for _ in cols)
    insert_sql = f'INSERT INTO "{table_name}" VALUES ({placeholders})'
    for row in table.iter_rows():
        values = []
        for col in cols:
            v = row[col]
            if v is not None and isinstance(v, bool):
                values.append(1 if v else 0)
            else:
                values.append(v)
        conn.execute(insert_sql, values)
    conn.commit()
    return table_name


def join_tables(
    left: DataTable,
    right: DataTable,
    left_on: str | list[str],
    right_on: str | list[str] | None = None,
    how: str = "inner",
) -> DataTable:
    """Join two DataTable objects using SQL JOIN syntax.

    Args:
        left: The left DataTable.
        right: The right DataTable.
        left_on: Column name(s) from the left table to join on.
        right_on: Column name(s) from the right table to join on.
            Defaults to left_on when not provided.
        how: Type of join: "inner", "left", "right", or "outer".

    Returns:
        A new DataTable with the joined result.
    """
    if right_on is None:
        right_on = left_on
    if isinstance(left_on, str):
        left_on = [left_on]
    if isinstance(right_on, str):
        right_on = [right_on]
    conn = sqlite3.connect(":memory:")
    conn.row_factory = sqlite3.Row
    try:
        _load_table(conn, left, "_left")
        _load_table(conn, right, "_right")
        on_clauses = [f'_left."{l}" = _right."{r}"' for l, r in zip(left_on, right_on)]
        on_str = " AND ".join(on_clauses)

        seen = set()
        select_parts = []
        out_columns = []
        for c in left.columns:
            alias = c if c not in seen else f"left_{c}"
            seen.add(c)
            select_parts.append(f'_left."{c}" AS "{alias}"')
            out_columns.append(alias)
        for c in right.columns:
            alias = c if c not in seen else f"right_{c}"
            seen.add(c)
            select_parts.append(f'_right."{c}" AS "{alias}"')
            out_columns.append(alias)

        how_map = {"inner": "INNER JOIN", "left": "LEFT JOIN", "right": "RIGHT JOIN", "outer": "FULL OUTER JOIN"}
        join_type = how_map.get(how, "INNER JOIN")
        select_str = ", ".join(select_parts)
        sql = f"SELECT {select_str} FROM _left {join_type} _right ON {on_str}"
        cursor = conn.execute(sql)
        rows = cursor.fetchall()
        if not rows:
            return DataTable()
        data: dict[str, list[Any]] = {col: [] for col in out_columns}
        for row in rows:
            for col in out_columns:
                data[col].append(row[col])
        return DataTable(data=data)
    finally:
        conn.close()


def deduplicate_sql(table: DataTable, columns: list[str] | None = None) -> DataTable:
    """Remove duplicate rows from a DataTable based on specified columns.

    Args:
        table: The source DataTable.
        columns: Column(s) to check for duplicates. Defaults to all columns.

    Returns:
        A new DataTable with duplicates removed.
    """
    conn = sqlite3.connect(":memory:")
    conn.row_factory = sqlite3.Row
    try:
        _load_table(conn, table, "_t")
        cols = columns if columns else table.columns
        col_str = ", ".join(f'"{c}"' for c in cols)
        rowid_cols = ", ".join(f'MIN(rowid) as _keep' for _ in range(1))
        sql = f"SELECT * FROM _t WHERE rowid IN (SELECT MIN(rowid) FROM _t GROUP BY {col_str})"
        cursor = conn.execute(sql)
        rows = cursor.fetchall()
        if not rows:
            return DataTable()
        columns_out = [desc[0] for desc in cursor.description]
        data: dict[str, list[Any]] = {col: [] for col in columns_out}
        for row in rows:
            for col in columns_out:
                data[col].append(row[col])
        return DataTable(data=data)
    finally:
        conn.close()


def filter_sql(table: DataTable, condition: str) -> DataTable:
    """Filter rows in a DataTable using a SQL WHERE condition.

    Args:
        table: The source DataTable.
        condition: A SQL WHERE clause (e.g. "age > 30").

    Returns:
        A new DataTable containing only matching rows.
    """
    conn = sqlite3.connect(":memory:")
    conn.row_factory = sqlite3.Row
    try:
        _load_table(conn, table, "_t")
        sql = f"SELECT * FROM _t WHERE {condition}"
        cursor = conn.execute(sql)
        rows = cursor.fetchall()
        if not rows:
            return DataTable()
        columns = [desc[0] for desc in cursor.description]
        data: dict[str, list[Any]] = {col: [] for col in columns}
        for row in rows:
            for col in columns:
                data[col].append(row[col])
        return DataTable(data=data)
    finally:
        conn.close()
