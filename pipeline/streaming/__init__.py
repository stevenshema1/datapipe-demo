"""Streaming data readers and chunked processing utilities.

Provides CSVStreamReader, JSONStreamReader, and ChunkedProcessor for
processing large datasets in configurable batches.
"""

from __future__ import annotations

import csv
import io
import json
import math
from typing import Any, Callable, Generator

from pipeline.core.datatable import DataTable


ChunkCallback = Callable[[DataTable, int], None]


class CSVStreamReader:
    """Stream a CSV file in chunks, yielding DataTable objects.

    Iteration produces one DataTable per chunk. The process() method
    applies a transform and merges results across all chunks.
    """
    def __init__(
        self,
        filepath: str,
        chunk_size: int = 1000,
        delimiter: str = ",",
        encoding: str = "utf-8",
    ):
        """Initialize the CSV stream reader.

        Args:
            filepath: Path to the CSV file.
            chunk_size: Number of rows per chunk.
            delimiter: Field delimiter character.
            encoding: File encoding.
        """
        self.filepath = filepath
        self.chunk_size = chunk_size
        self.delimiter = delimiter
        self.encoding = encoding

    def __iter__(self) -> Generator[DataTable, None, None]:
        with open(self.filepath, "r", encoding=self.encoding, newline="") as f:
            reader = csv.reader(f, delimiter=self.delimiter)
            header = next(reader, None)
            if header is None:
                return
            chunk_data: dict[str, list[str]] = {col: [] for col in header}
            chunk_index = 0
            for row in reader:
                if not row or all(cell.strip() == "" for cell in row):
                    continue
                padded = list(row) + [""] * (len(header) - len(row))
                for i, col in enumerate(header):
                    chunk_data[col].append(padded[i])
                if len(chunk_data[header[0]]) >= self.chunk_size:
                    yield DataTable(data=chunk_data)
                    chunk_data = {col: [] for col in header}
                    chunk_index += 1
            if chunk_data[header[0]]:
                yield DataTable(data=chunk_data)

    def process(
        self,
        transform: Callable[[DataTable], DataTable],
        callback: ChunkCallback | None = None,
    ) -> DataTable:
        """Read the CSV in chunks, apply a transform, and merge the results.

        Args:
            transform: Callable that receives a DataTable chunk and returns
                a transformed DataTable.
            callback: Optional per-chunk callback receiving the transformed
                table and chunk index.

        Returns:
            A single merged DataTable from all processed chunks.
        """
        merged: dict[str, list[Any]] = {}
        for i, chunk in enumerate(self):
            result = transform(chunk)
            if callback:
                callback(result, i)
            if not merged:
                merged = {col: [] for col in result.columns}
            for col in merged:
                merged[col].extend(result.get_column(col) if col in result.columns else [None] * result.nrows)
        return DataTable(data=merged) if merged else DataTable()


class JSONStreamReader:
    """Stream a JSON file in chunks, yielding DataTable objects.

    Handles both JSON arrays and single objects. Each chunk is a
    fixed-size slice of the data converted to a DataTable.
    """

    def __init__(self, filepath: str, chunk_size: int = 1000):
        """Initialize the JSON stream reader.

        Args:
            filepath: Path to the JSON file.
            chunk_size: Number of records per chunk.
        """
        self.filepath = filepath
        self.chunk_size = chunk_size

    def __iter__(self) -> Generator[DataTable, None, None]:
        with open(self.filepath, "r", encoding="utf-8") as f:
            data = json.load(f)
        if not isinstance(data, list):
            data = [data]
        for i in range(0, len(data), self.chunk_size):
            chunk_data = data[i : i + self.chunk_size]
            if not chunk_data:
                continue
            columns = set()
            for record in chunk_data:
                columns.update(record.keys())
            columns = sorted(columns)
            result: dict[str, list[Any]] = {col: [] for col in columns}
            for record in chunk_data:
                for col in columns:
                    result[col].append(record.get(col))
            yield DataTable(data=result)


class ChunkedProcessor:
    """Split a DataTable into chunks and apply map/reduce operations.

    Useful for processing large tables in smaller batches to control
    memory usage.
    """

    def __init__(self, chunk_size: int = 10000):
        """Initialize the chunked processor.

        Args:
            chunk_size: Maximum number of rows per chunk.
        """
        self.chunk_size = chunk_size
        self._chunks: list[DataTable] = []

    def add(self, table: DataTable) -> None:
        """Split a DataTable into chunks and store them internally.

        Args:
            table: The DataTable to split.
        """
        if table.nrows == 0:
            return
        n = table.nrows
        for start in range(0, n, self.chunk_size):
            end = min(start + self.chunk_size, n)
            chunk_data: dict[str, list[Any]] = {}
            for col in table.columns:
                chunk_data[col] = table.get_column(col)[start:end]
            self._chunks.append(DataTable(data=chunk_data))

    def map(self, func: Callable[[DataTable], DataTable]) -> DataTable:
        """Apply a function to every stored chunk and merge results.

        Args:
            func: A callable that takes a DataTable and returns a DataTable.

        Returns:
            A merged DataTable from all mapped chunks.
        """
        results = [func(chunk) for chunk in self._chunks]
        if not results:
            return DataTable()
        merged: dict[str, list[Any]] = {}
        for col in results[0].columns:
            merged[col] = []
        for result in results:
            for col in merged:
                if col in result.columns:
                    merged[col].extend(result.get_column(col))
                else:
                    merged[col].extend([None] * result.nrows)
        return DataTable(data=merged)

    def reduce(
        self,
        func: Callable[[DataTable, DataTable], DataTable],
        initial: DataTable | None = None,
    ) -> DataTable:
        """Reduce all stored chunks into a single DataTable.

        Args:
            func: A binary reduction function (accumulator, chunk) -> DataTable.
            initial: Optional initial accumulator value.

        Returns:
            The final reduced DataTable.
        """
        if not self._chunks:
            return initial or DataTable()
        accumulator = initial if initial is not None else self._chunks[0]
        start = 1 if initial is None else 0
        for i in range(start, len(self._chunks)):
            accumulator = func(accumulator, self._chunks[i])
        return accumulator

    def clear(self) -> None:
        """Remove all stored chunks from the processor."""
        self._chunks.clear()
