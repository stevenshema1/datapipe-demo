"""CSV export for DataTable.

Writes a DataTable to a CSV file or returns the CSV content as a string.
"""

from __future__ import annotations

import csv
import io

from pipeline.core.datatable import DataTable


def write_csv(table: DataTable, filepath: str | None = None) -> str | None:
    """Write a DataTable to CSV.

    If *filepath* is provided the CSV is written to disk and ``None`` is
    returned. Otherwise the CSV content is returned as a string.

    Args:
        table: The DataTable to export.
        filepath: Optional output file path. When ``None`` the CSV is
            returned as a string.

    Returns:
        The CSV string if *filepath* is ``None``, otherwise ``None``.
    """
    output = io.StringIO() if filepath is None else None
    f = open(filepath, "w", newline="", encoding="utf-8") if filepath else output

    if output is None:
        f = open(filepath, "w", newline="", encoding="utf-8")

    writer = csv.writer(f)
    writer.writerow(table.columns)
    for row in table.iter_rows():
        writer.writerow(str(row[c]) if row[c] is not None else "" for c in table.columns)

    if output is not None:
        return output.getvalue()

    f.close()
    return None
