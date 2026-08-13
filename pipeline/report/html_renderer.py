"""Basic HTML table rendering for DataTable.

Generates a standalone HTML page with a styled table representation
of a DataTable, and provides a convenience function to save it to disk.
"""

from __future__ import annotations

from pipeline.core.datatable import DataTable


def render_html(table: DataTable, title: str = "Data Report") -> str:
    """Generate a standalone HTML page with a DataTable rendered as a table.

    Args:
        table: The DataTable to render.
        title: Page title used in both ``<title>`` and ``<h1>``.

    Returns:
        A complete HTML document string.
    """
    parts = [f"<!DOCTYPE html><html><head><meta charset=\"utf-8\"><title>{title}</title>"]
    parts.append("<style>")
    parts.append("body { font-family: -apple-system, sans-serif; margin: 2rem; }")
    parts.append("table { border-collapse: collapse; width: 100%; }")
    parts.append("th, td { border: 1px solid #ddd; padding: 8px; text-align: left; }")
    parts.append("th { background-color: #f4f4f4; font-weight: 600; }")
    parts.append("tr:nth-child(even) { background-color: #fafafa; }")
    parts.append("</style></head><body>")
    parts.append(f"<h1>{title}</h1>")
    parts.append(f"<p>{table.nrows} rows &times; {len(table.columns)} columns</p>")
    parts.append("<table><thead><tr>")
    for col in table.columns:
        parts.append(f"<th>{col}</th>")
    parts.append("</tr></thead><tbody>")
    for row in table.iter_rows():
        parts.append("<tr>")
        for col in table.columns:
            val = row[col]
            cell = str(val) if val is not None else "<em>null</em>"
            parts.append(f"<td>{cell}</td>")
        parts.append("</tr>")
    parts.append("</tbody></table></body></html>")
    return "\n".join(parts)


def save_html(table: DataTable, filepath: str, title: str = "Data Report") -> None:
    """Render a DataTable to HTML and write it to a file.

    Args:
        table: The DataTable to render.
        filepath: Destination file path.
        title: Page title.

    Raises:
        OSError: If the file cannot be written.
    """
    html = render_html(table, title)
    with open(filepath, "w", encoding="utf-8") as f:
        f.write(html)
