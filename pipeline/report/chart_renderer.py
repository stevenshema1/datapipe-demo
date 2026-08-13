"""Text and HTML chart rendering utilities for DataTable.

Provides functions to render horizontal bar charts (text and HTML/SVG)
and text-based histograms from DataTable columns or raw value lists.
"""

from __future__ import annotations

from typing import Any

from pipeline.core.datatable import DataTable


def render_bar_chart(table: DataTable, label_col: str, value_col: str, title: str = "", width: int = 40) -> str:
    """Render a horizontal text-based bar chart from two DataTable columns.

    Args:
        table: Source DataTable.
        label_col: Column name for bar labels.
        value_col: Column name for bar values (must be numeric).
        title: Optional chart title printed above the chart.
        width: Maximum character width of the bar area.

    Returns:
        A multi-line string with the rendered bar chart, or empty string
        if no numeric data is available.
    """
    labels = table.get_column(label_col)
    values = table.get_column(value_col)

    numeric_vals = [(i, v) for i, v in enumerate(values) if v is not None and isinstance(v, (int, float))]
    if not numeric_vals:
        return ""

    max_val = max(v for _, v in numeric_vals)
    if max_val == 0:
        return ""

    lines: list[str] = []
    if title:
        lines.append(f"  {title}")
        lines.append("")

    for i, _ in numeric_vals:
        label = str(labels[i]) if labels[i] is not None else "null"
        val = float(values[i])
        bar_len = max(1, int((val / max_val) * width))
        bar = "#" * bar_len
        lines.append(f"  {label:<20} | {bar} {val}")

    return "\n".join(lines)


def render_histogram(values: list[float], bins: int = 10, width: int = 40, title: str = "") -> str:
    """Render a text-based histogram for a list of numeric values.

    Args:
        values: List of numeric values to bin and display.
        bins: Number of equal-width bins.
        width: Maximum character width of the bar area.
        title: Optional title printed above the histogram.

    Returns:
        A multi-line string with the histogram, or a short message if
        no data or all values are identical.
    """
    if not values:
        return ""
    min_v = min(values)
    max_v = max(values)
    if min_v == max_v:
        return f"  All values = {min_v}"

    bin_width = (max_v - min_v) / bins
    counts = [0] * bins
    for v in values:
        idx = min(int((v - min_v) / bin_width), bins - 1)
        counts[idx] += 1

    max_count = max(counts) if counts else 1
    lines: list[str] = []
    if title:
        lines.append(f"  {title}")
        lines.append("")

    for i in range(bins):
        low = min_v + i * bin_width
        high = low + bin_width
        bar_len = max(1, int((counts[i] / max_count) * width))
        bar = "#" * bar_len
        lines.append(f"  [{low:>8.2f} - {high:>8.2f}] | {bar} {counts[i]}")

    return "\n".join(lines)


def render_html_chart(table: DataTable, label_col: str, value_col: str, title: str = "") -> str:
    """Render an inline SVG horizontal bar chart from two DataTable columns.

    Args:
        table: Source DataTable.
        label_col: Column name for bar labels.
        value_col: Column name for bar values (must be numeric).
        title: Optional chart title rendered as a heading inside the SVG wrapper.

    Returns:
        An HTML string containing an SVG bar chart wrapped in a ``<div class="chart">``,
        or a paragraph describing why no chart could be produced.
    """
    labels = table.get_column(label_col)
    values = table.get_column(value_col)

    numeric = [(str(labels[i]) if labels[i] is not None else "null", values[i])
               for i in range(table.nrows)
               if values[i] is not None and isinstance(values[i], (int, float))]

    if not numeric:
        return "<p>No numeric data for chart</p>"

    max_val = max(v for _, v in numeric)
    if max_val == 0:
        return "<p>All values are zero</p>"

    parts = [f"<div class=\"chart\"><h3>{title}</h3><svg viewBox=\"0 0 600 {len(numeric) * 30 + 40}\" xmlns=\"http://www.w3.org/2000/svg\">"]
    for i, (label, val) in enumerate(numeric):
        bar_height = 20
        y = i * 30 + 20
        bar_width = max(2, int((val / max_val) * 400))
        parts.append(f"  <text x=\"0\" y=\"{y + 15}\" font-size=\"12\">{label}</text>")
        parts.append(f"  <rect x=\"120\" y=\"{y}\" width=\"{bar_width}\" height=\"{bar_height}\" fill=\"#4a90d9\" />")
        parts.append(f"  <text x=\"{120 + bar_width + 5}\" y=\"{y + 15}\" font-size=\"11\">{val}</text>")

    parts.append("</svg></div>")
    return "\n".join(parts)
