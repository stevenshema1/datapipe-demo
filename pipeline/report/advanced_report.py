"""Advanced HTML report generation with statistics, charts, and data preview.

Builds a comprehensive self-contained HTML report from a DataTable, including
column statistics, bar chart SVGs, a data preview table, and metadata.
"""

from __future__ import annotations

import json
from typing import Any

from pipeline.core.datatable import DataTable
from pipeline.report.html_renderer import render_html


def _h(s: Any) -> str:
    return str(s).replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")


def _render_stats(table: DataTable) -> str:
    rows = []
    for col in table.columns:
        vals = table.get_column(col)
        numeric = [v for v in vals if isinstance(v, (int, float))]
        nulls = vals.count(None)
        row = f"<tr><td>{_h(col)}</td><td>{len(vals)}</td><td>{nulls}</td>"
        if numeric:
            import statistics
            row += f"<td>{statistics.mean(numeric):.2f}</td><td>{min(numeric)}</td><td>{max(numeric)}</td>"
        else:
            row += "<td>N/A</td><td>N/A</td><td>N/A</td>"
        row += "</tr>"
        rows.append(row)
    return f"""<table>
<thead><tr><th>Column</th><th>Count</th><th>Nulls</th><th>Mean</th><th>Min</th><th>Max</th></tr></thead>
<tbody>{"".join(rows)}</tbody>
</table>"""


def _render_data_preview(table: DataTable, max_rows: int = 20) -> str:
    if table.nrows == 0:
        return "<p>No data</p>"
    headers = "".join(f"<th>{_h(c)}</th>" for c in table.columns)
    rows = []
    for i in range(min(table.nrows, max_rows)):
        row = table[i]
        rows.append("<tr>" + "".join(
            f"<td>{_h(row[c]) if row[c] is not None else '<span class=\"null\">NULL</span>'}</td>"
            for c in table.columns
        ) + "</tr>")
    if table.nrows > max_rows:
        rows.append(f'<tr><td colspan="{len(table.columns)}" style="text-align:center;font-style:italic;">... {table.nrows - max_rows} more rows</td></tr>')
    return f"""<table>
<thead><tr>{headers}</tr></thead>
<tbody>{"".join(rows)}</tbody>
</table>"""


def _render_bar_chart_svg(table: DataTable, column: str, max_bars: int = 20) -> str:
    vals = table.get_column(column)
    numeric = [(i, v) for i, v in enumerate(vals) if isinstance(v, (int, float))]
    if not numeric:
        return ""
    numeric = numeric[:max_bars]
    max_v = max(v for _, v in numeric)
    min_v = min(v for _, v in numeric)
    span = max_v - min_v if max_v != min_v else 1
    w = 600
    h = 200
    bar_w = max(8, (w - 60) // len(numeric))
    bars = []
    for idx, (i, v) in enumerate(numeric):
        bh = max(2, ((v - min_v) / span) * (h - 40))
        x = 40 + idx * (bar_w + 2)
        y = h - 20 - bh
        bars.append(f'<rect x="{x}" y="{y}" width="{bar_w - 2}" height="{bh}" fill="#3b82f6" rx="2"/>')
    return f"""<svg width="{w}" height="{h}" xmlns="http://www.w3.org/2000/svg" style="margin:10px 0;">
<line x1="40" y1="{h - 20}" x2="{w - 20}" y2="{h - 20}" stroke="#ccc"/>
<text x="20" y="{h - 20 - (h - 40) // 2}" text-anchor="middle" fill="#666" font-size="11" transform="rotate(-90, 20, {h - 20 - (h - 40) // 2})">{_h(column)}</text>
{''.join(bars)}
</svg>"""


def generate_advanced_report(

    table: DataTable,
    title: str = "Data Report",
    include_stats: bool = True,
    include_charts: bool = True,
    include_preview: bool = True,
    max_preview_rows: int = 20,
) -> str:
    """Generate a complete advanced HTML report for a DataTable.

    Produces a styled HTML document containing optional column statistics,
    inline SVG bar charts, a data preview table, and metadata sections.

    Args:
        table: The DataTable to report on.
        title: Report page title.
        include_stats: Whether to include the column statistics section.
        include_charts: Whether to include SVG bar chart sections.
        include_preview: Whether to include the data preview table.
        max_preview_rows: Maximum data rows shown in the preview.

    Returns:
        A string containing the full HTML document.
    """
    sections = []

    if include_stats:
        sections.append(f"""<section>
<h2>Column Statistics</h2>
{_render_stats(table)}
</section>""")

    if include_charts:
        chart_sections = []
        for col in table.columns:
            svg = _render_bar_chart_svg(table, col)
            if svg:
                chart_sections.append(f"""<div class="chart">
<h3>{_h(col)}</h3>
{svg}</div>""")
        if chart_sections:
            sections.append(f"""<section>
<h2>Charts</h2>
<div class="chart-grid">{"".join(chart_sections)}</div>
</section>""")

    if include_preview:
        sections.append(f"""<section>
<h2>Data Preview</h2>
{_render_data_preview(table, max_preview_rows)}
</section>""")

    sections.append(f"""<section>
<h2>Metadata</h2>
<table>
<thead><tr><th>Property</th><th>Value</th></tr></thead>
<tbody>
<tr><td>Rows</td><td>{table.nrows}</td></tr>
<tr><td>Columns</td><td>{len(table.columns)}</td></tr>
<tr><td>Column Names</td><td>{", ".join(_h(c) for c in table.columns)}</td></tr>
</tbody>
</table>
</section>""")

    return f"""<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="utf-8">
<title>{_h(title)}</title>
<style>
body {{ font-family: -apple-system, BlinkMacSystemFont, 'Segoe UI', Roboto, sans-serif; max-width: 960px; margin: 0 auto; padding: 20px; background: #f8fafc; color: #1e293b; }}
h1 {{ font-size: 28px; border-bottom: 2px solid #2563eb; padding-bottom: 8px; }}
h2 {{ font-size: 20px; margin-top: 24px; color: #334155; }}
h3 {{ font-size: 16px; color: #475569; }}
table {{ width: 100%; border-collapse: collapse; margin: 12px 0; background: white; border-radius: 8px; overflow: hidden; box-shadow: 0 1px 3px rgba(0,0,0,0.1); }}
th {{ background: #1e293b; color: white; padding: 10px 14px; text-align: left; }}
td {{ padding: 8px 14px; border-bottom: 1px solid #e2e8f0; }}
tr:hover td {{ background: #f1f5f9; }}
.chart-grid {{ display: flex; flex-wrap: wrap; gap: 16px; }}
.chart {{ background: white; padding: 16px; border-radius: 8px; box-shadow: 0 1px 3px rgba(0,0,0,0.1); }}
.null {{ color: #94a3b8; font-style: italic; }}
section {{ margin: 20px 0; }}
</style>
</head>
<body>
<h1>{_h(title)}</h1>
<p>Generated report with {table.nrows} rows and {len(table.columns)} columns.</p>
{"".join(sections)}
</body>
</html>"""
