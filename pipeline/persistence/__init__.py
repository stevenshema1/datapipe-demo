"""SQLite-backed persistence layer for DataTable datasets and pipeline metadata.

Provides PipelineStore for saving, loading, and managing datasets,
pipeline runs, and export history.
"""

from __future__ import annotations

import json
import os
import sqlite3
import time
from pathlib import Path
from typing import Any

from pipeline.core.datatable import DataTable


class PipelineStore:
    """Persistent storage for DataTable objects and pipeline tracking data.

    Uses SQLite tables to store dataset snapshots, row-level data,
    pipeline run records, and export history.
    """
    def __init__(self, db_path: str = ".pipeline_store.db"):
        """Open (or create) the persistent store database.

        Args:
            db_path: Filesystem path to the SQLite database file.
        """
        self.db_path = db_path
        self._conn: sqlite3.Connection | None = None
        self._init_db()

    @property
    def conn(self) -> sqlite3.Connection:
        if self._conn is None:
            self._conn = sqlite3.connect(self.db_path)
            self._conn.row_factory = sqlite3.Row
        return self._conn

    def _init_db(self) -> None:
        c = self.conn
        c.execute("""
            CREATE TABLE IF NOT EXISTS datasets (
                name TEXT PRIMARY KEY,
                created_at REAL,
                updated_at REAL,
                nrows INTEGER,
                ncols INTEGER,
                columns TEXT,
                metadata TEXT
            )
        """)
        c.execute("""
            CREATE TABLE IF NOT EXISTS dataset_rows (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                dataset_name TEXT,
                row_index INTEGER,
                row_data TEXT,
                FOREIGN KEY (dataset_name) REFERENCES datasets(name)
            )
        """)
        c.execute("""
            CREATE TABLE IF NOT EXISTS pipeline_runs (
                id TEXT PRIMARY KEY,
                dataset_name TEXT,
                config TEXT,
                started_at REAL,
                completed_at REAL,
                status TEXT,
                result TEXT
            )
        """)
        c.execute("""
            CREATE TABLE IF NOT EXISTS export_history (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                dataset_name TEXT,
                format TEXT,
                path TEXT,
                created_at REAL,
                nrows INTEGER
            )
        """)
        self.conn.commit()

    def save_dataset(self, name: str, table: DataTable, metadata: dict[str, Any] | None = None) -> None:
        """Persist a DataTable under a given name, replacing any existing entry.

        Args:
            name: Unique dataset name.
            table: The DataTable to save.
            metadata: Optional arbitrary metadata dict to store alongside.
        """
        now = time.time()
        columns_json = json.dumps(table.columns)
        meta_json = json.dumps(metadata or {})
        self.conn.execute(
            "INSERT OR REPLACE INTO datasets (name, created_at, updated_at, nrows, ncols, columns, metadata) "
            "VALUES (?, ?, ?, ?, ?, ?, ?)",
            (name, now, now, table.nrows, len(table.columns), columns_json, meta_json),
        )
        self.conn.execute("DELETE FROM dataset_rows WHERE dataset_name = ?", (name,))
        rows_data = [
            (name, i, json.dumps(dict(row), default=str))
            for i, row in enumerate(table.iter_rows())
        ]
        self.conn.executemany(
            "INSERT INTO dataset_rows (dataset_name, row_index, row_data) VALUES (?, ?, ?)",
            rows_data,
        )
        self.conn.commit()

    def load_dataset(self, name: str) -> DataTable | None:
        """Load a previously saved DataTable by name.

        Args:
            name: The dataset name.

        Returns:
            The DataTable if found, otherwise None.
        """
        row = self.conn.execute(
            "SELECT columns, nrows FROM datasets WHERE name = ?", (name,)
        ).fetchone()
        if row is None:
            return None
        columns = json.loads(row["columns"])
        data_rows = self.conn.execute(
            "SELECT row_data FROM dataset_rows WHERE dataset_name = ? ORDER BY row_index",
            (name,),
        ).fetchall()
        if not data_rows:
            return DataTable(data={col: [] for col in columns})
        result: dict[str, list[Any]] = {col: [] for col in columns}
        for r in data_rows:
            rd = json.loads(r["row_data"])
            for col in columns:
                result[col].append(rd.get(col))
        return DataTable(data=result)

    def list_datasets(self) -> list[dict[str, Any]]:
        """Return metadata for all stored datasets.

        Returns:
            List of dicts with keys: name, created_at, nrows, ncols.
        """
        rows = self.conn.execute(
            "SELECT name, created_at, nrows, ncols FROM datasets ORDER BY updated_at DESC"
        ).fetchall()
        return [dict(r) for r in rows]

    def delete_dataset(self, name: str) -> bool:
        """Remove a dataset and its rows from the store.

        Args:
            name: The dataset name to delete.

        Returns:
            True if a dataset was deleted, False otherwise.
        """
        self.conn.execute("DELETE FROM dataset_rows WHERE dataset_name = ?", (name,))
        c = self.conn.execute("DELETE FROM datasets WHERE name = ?", (name,))
        self.conn.commit()
        return c.rowcount > 0

    def save_run(
        self,
        run_id: str,
        dataset_name: str,
        config: dict[str, Any],
        status: str,
        result: Any = None,
    ) -> None:
        """Record a pipeline run in the store.

        Args:
            run_id: Unique run identifier.
            dataset_name: Name of the dataset involved.
            config: Pipeline configuration dict.
            status: Run status string.
            result: Optional result payload (will be JSON-serialized).
        """
        self.conn.execute(
            "INSERT OR REPLACE INTO pipeline_runs (id, dataset_name, config, started_at, completed_at, status, result) "
            "VALUES (?, ?, ?, ?, ?, ?, ?)",
            (run_id, dataset_name, json.dumps(config), time.time(), time.time(), status, json.dumps(result, default=str)),
        )
        self.conn.commit()

    def list_runs(self, limit: int = 20) -> list[dict[str, Any]]:
        """Return recent pipeline run records.

        Args:
            limit: Maximum number of runs to return.

        Returns:
            List of run dicts ordered by start time descending.
        """
        rows = self.conn.execute(
            "SELECT * FROM pipeline_runs ORDER BY started_at DESC LIMIT ?", (limit,)
        ).fetchall()
        return [dict(r) for r in rows]

    def record_export(self, dataset_name: str, fmt: str, path: str, nrows: int) -> None:
        """Log an export operation for auditing.

        Args:
            dataset_name: Name of the exported dataset.
            fmt: Export format (e.g. "csv").
            path: Output file path.
            nrows: Number of rows exported.
        """
        self.conn.execute(
            "INSERT INTO export_history (dataset_name, format, path, created_at, nrows) VALUES (?, ?, ?, ?, ?)",
            (dataset_name, fmt, path, time.time(), nrows),
        )
        self.conn.commit()

    def close(self) -> None:
        """Close the underlying SQLite connection."""
        if self._conn:
            self._conn.close()
            self._conn = None
