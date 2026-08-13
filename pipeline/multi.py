from __future__ import annotations

"""Batch processing, file merging, and file-summary utilities.

Provides ``DataLoader`` for reading mixed-format files,
``batch_process`` for parallel-ish iteration, ``merge_files``
for concatenation or SQL-style joins, and ``file_summary``
for quick metadata extraction.
"""

import io
import os
from typing import Any, Callable

from pipeline.core.datatable import DataTable
from pipeline.ingest.csv_reader import read_csv
from pipeline.ingest.json_reader import read_json


BatchCallback = Callable[[str, DataTable, int, int], None]


class DataLoader:
    """Reads CSV and JSON files into ``DataTable`` objects based on extension."""

    def __init__(self, encoding: str = "utf-8-sig", delimiter: str = ","):
        self.encoding = encoding
        self.delimiter = delimiter

    def load(self, path: str) -> DataTable:
        """Read a file and return a ``DataTable``.

        Args:
            path: Path to the input file (``.csv`` or ``.json``).

        Returns:
            A ``DataTable`` populated with the file contents.
        """
        ext = os.path.splitext(path)[1].lower()
        with open(path, "r", encoding=self.encoding) as f:
            raw = f.read()
        if ext == ".json":
            return read_json(io.StringIO(raw))
        return read_csv(io.StringIO(raw), delimiter=self.delimiter)


def batch_process(
    paths: list[str],
    transform: Callable[[DataTable], DataTable] | None = None,
    callback: BatchCallback | None = None,
    max_workers: int = 1,
) -> dict[str, DataTable]:
    """Load multiple files, optionally applying a transform to each.

    Args:
        paths: List of file paths to process.
        transform: Optional callable applied to each ``DataTable`` after loading.
        callback: Optional callback ``(name, table, index, total)`` per file.
        max_workers: Number of workers (currently unused; sequential only).

    Returns:
        Dictionary mapping basenames (without extension) to ``DataTable`` objects.

    Raises:
        Exception: Re-raises any exception encountered during load/transform.
    """
    results: dict[str, DataTable] = {}
    loader = DataLoader()
    for idx, path in enumerate(paths):
        try:
            dt = loader.load(path)
            if transform:
                dt = transform(dt)
            name = os.path.splitext(os.path.basename(path))[0]
            results[name] = dt
            if callback:
                callback(name, dt, idx + 1, len(paths))
        except Exception as e:
            if callback:
                callback(os.path.basename(path), DataTable(), idx + 1, len(paths))
            raise
    return results


def merge_files(
    paths: list[str],
    how: str = "concat",
    on: str | list[str] | None = None,
    callback: BatchCallback | None = None,
) -> DataTable:
    """Load and merge multiple files using concat, inner, left, or outer join.

    Args:
        paths: List of file paths to merge.
        how: Merge strategy — ``"concat"``, ``"inner"``, ``"left"``, or ``"outer"``.
        on: Column(s) to join on (required for non-concat strategies).
        callback: Optional callback ``(name, table, index, total)`` per file.

    Returns:
        A single merged ``DataTable``.

    Raises:
        ValueError: If ``how`` is not a recognised merge mode.
    """
    loader = DataLoader()
    tables: list[DataTable] = []
    for idx, path in enumerate(paths):
        dt = loader.load(path)
        tables.append(dt)
        if callback:
            name = os.path.splitext(os.path.basename(path))[0]
            callback(name, dt, idx + 1, len(paths))
    if not tables:
        return DataTable()
    if how == "concat":
        result = tables[0]
        for t in tables[1:]:
            result = result.concat(t)
        return result
    if how in ("inner", "left", "outer"):
        if on is None:
            on = [c for c in tables[0].columns if c in tables[1].columns]
        result = tables[0]
        for t in tables[1:]:
            from pipeline.sql import join_tables
            result = join_tables(result, t, on, how=how)
        return result
    raise ValueError(f"Unknown merge mode: {how}")


def file_summary(paths: list[str]) -> list[dict[str, Any]]:
    """Return summary metadata for each file without raising on errors.

    Args:
        paths: List of file paths to inspect.

    Returns:
        List of dictionaries — each contains at least ``"file"`` plus
        ``"size"``, ``"rows"``, ``"columns"``, ``"col_names"`` on success,
        or ``"error"`` on failure.
    """
    summaries: list[dict[str, Any]] = []
    loader = DataLoader()
    for path in paths:
        try:
            dt = loader.load(path)
            summaries.append({
                "file": os.path.basename(path),
                "size": os.path.getsize(path),
                "rows": dt.nrows,
                "columns": len(dt.columns),
                "col_names": dt.columns,
            })
        except Exception as e:
            summaries.append({
                "file": os.path.basename(path),
                "error": str(e),
            })
    return summaries
