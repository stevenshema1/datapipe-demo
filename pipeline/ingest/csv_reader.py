"""CSV file reading and writing utilities.

Provides functions to parse CSV data into DataTable objects and to
serialize DataTable objects back to CSV format.
"""

from __future__ import annotations

import csv
import io
from typing import Any

from pipeline.core.datatable import DataTable


def read_csv(
    filepath_or_buffer: str | io.TextIOBase,
    delimiter: str = ",",
    has_header: bool = True,
    encoding: str = "utf-8-sig",
    skip_rows: int = 0,
    null_values: set[str] | None = None,
    strip_whitespace: bool = True,
    skip_blank_lines: bool = True,
    max_rows: int | None = None,
) -> DataTable:
    """Read a CSV file or text stream into a DataTable.

    Args:
        filepath_or_buffer: Path to a CSV file or a text-mode IO stream.
        delimiter: Field delimiter character.
        has_header: Whether the first row contains column names.
        encoding: File encoding when reading from a path.
        skip_rows: Number of leading rows to skip before the header/data.
        null_values: Set of string values to treat as null.
        strip_whitespace: Strip leading/trailing whitespace from cells.
        skip_blank_lines: Skip entirely empty rows.
        max_rows: Maximum number of data rows to read.

    Returns:
        A DataTable populated with the parsed CSV content.

    Raises:
        FileNotFoundError: If filepath_or_buffer is a string path that
            does not exist.
    """
    if isinstance(filepath_or_buffer, str):
        with open(filepath_or_buffer, "r", encoding=encoding, newline="") as f:
            return _parse_csv(f, delimiter, has_header, skip_rows, null_values, strip_whitespace, skip_blank_lines, max_rows)
    return _parse_csv(filepath_or_buffer, delimiter, has_header, skip_rows, null_values, strip_whitespace, skip_blank_lines, max_rows)


def _to_null_value(val: str, null_values: set[str] | None) -> Any:
    if null_values and val in null_values:
        return None
    return val


def _parse_csv(
    f: io.TextIOBase,
    delimiter: str,
    has_header: bool,
    skip_rows: int,
    null_values: set[str] | None,
    strip_whitespace: bool,
    skip_blank_lines: bool,
    max_rows: int | None,
) -> DataTable:
    for _ in range(skip_rows):
        next(f, None)

    reader = csv.reader(f, delimiter=delimiter, skipinitialspace=strip_whitespace)

    rows: list[list[str]] = []
    for row in reader:
        if skip_blank_lines and (not row or all(cell.strip() == "" for cell in row)):
            continue
        rows.append(row)
        if max_rows is not None and len(rows) >= max_rows:
            break

    if not rows:
        return DataTable()

    if has_header:
        col_names = rows[0]
        data_rows = rows[1:]
    else:
        col_names = [f"col_{i}" for i in range(len(rows[0]))]
        data_rows = rows

    if not col_names:
        return DataTable()

    ncols = len(col_names)
    data: dict[str, list[Any]] = {name: [] for name in col_names}

    for row in data_rows:
        if skip_blank_lines and (not row or all(cell.strip() == "" for cell in row)):
            continue
        if len(row) > ncols:
            row = row[:ncols]
        elif len(row) < ncols:
            row = list(row) + [""] * (ncols - len(row))
        for i, name in enumerate(col_names):
            val = row[i]
            if strip_whitespace:
                val = val.strip()
            data[name].append(_to_null_value(val, null_values))

    return DataTable(data=data)


def write_csv(
    table: DataTable,
    path: str | io.TextIOBase,
    delimiter: str = ",",
    include_header: bool = True,
    null_representation: str = "",
) -> str | None:
    """Write a DataTable to a CSV file or text stream.

    Args:
        table: The DataTable to serialize.
        path: Path to the output file or a text-mode IO stream.
        delimiter: Field delimiter character.
        include_header: Whether to write a header row with column names.
        null_representation: String to use for None values.

    Returns:
        The CSV content as a string if path is a StringIO, otherwise None.
    """
    if isinstance(path, str):
        f = open(path, "w", encoding="utf-8", newline="")
    else:
        f = path

    writer = csv.writer(f, delimiter=delimiter)
    if include_header:
        writer.writerow(table.columns)
    for i in range(table.nrows):
        row = []
        for col in table.columns:
            val = table.get_column(col)[i]
            row.append(val if val is not None else null_representation)
        writer.writerow(row)

    if isinstance(path, str):
        f.close()
        return None

    if isinstance(path, io.StringIO):
        return path.getvalue()

    return None
