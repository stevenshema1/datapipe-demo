"""Console-friendly text rendering for DataTable.

Formats a DataTable as a plain-text grid suitable for terminal display.
"""

from __future__ import annotations

from pipeline.core.datatable import DataTable


def render_console(table: DataTable, max_rows: int = 20) -> str:
    """Render a DataTable as a formatted plain-text grid.

    Columns are padded to uniform widths for alignment. Rows beyond
    *max_rows* are omitted with a summary message.

    Args:
        table: The DataTable to render.
        max_rows: Maximum number of data rows to display.

    Returns:
        A string with the rendered table, including a header line with
        row and column counts.
    """
    if table.nrows == 0:
        return "DataTable: 0 rows"

    cols = table.columns
    col_widths = {}
    for col in cols:
        values = table.get_column(col)
        max_val = max(len(str(v)) if v is not None else 4 for v in values)
        col_widths[col] = max(max_val, len(col))

    header = " | ".join(c.ljust(col_widths[c]) for c in cols)
    sep = "-+-".join("-" * col_widths[c] for c in cols)

    lines = [f"DataTable: {table.nrows} rows x {len(cols)} columns", "", header, sep]

    display_rows = min(table.nrows, max_rows)
    for i in range(display_rows):
        row_data = table.get_column(cols[0])[i]
        row_str = " | ".join(
            (str(table.get_column(c)[i]) if table.get_column(c)[i] is not None else "null").ljust(col_widths[c])
            for c in cols
        )
        lines.append(row_str)

    if table.nrows > max_rows:
        lines.append(f"... ({table.nrows - max_rows} more rows)")

    return "\n".join(lines)
