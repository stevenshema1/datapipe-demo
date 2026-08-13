from pipeline.report.advanced_report import generate_advanced_report
from pipeline.core.datatable import DataTable


def test_report_basic():
    dt = DataTable.from_columns({"name": ["Alice", "Bob"], "age": [30, 25]})
    html = generate_advanced_report(dt, title="Test Report")
    assert "Test Report" in html
    assert "Alice" in html
    assert "Bob" in html
    assert "Column Statistics" in html
    assert "Charts" in html


def test_report_empty():
    dt = DataTable()
    html = generate_advanced_report(dt, title="Empty")
    assert "Empty" in html
    assert "0 rows" in html


def test_report_no_charts():
    dt = DataTable.from_columns({"name": ["Alice"]})
    html = generate_advanced_report(dt, include_charts=False)
    assert "Charts" not in html


def test_report_no_stats():
    dt = DataTable.from_columns({"x": [1]})
    html = generate_advanced_report(dt, include_stats=False)
    assert "Column Statistics" not in html


def test_report_metadata():
    dt = DataTable.from_columns({"x": [1, 2, 3]})
    html = generate_advanced_report(dt)
    assert "3 rows" in html
    assert "Rows" in html
    assert "Columns" in html


def test_report_svg_chart():
    dt = DataTable.from_columns({"val": [1, 5, 3, 8, 2]})
    html = generate_advanced_report(dt, include_charts=True, include_preview=False, include_stats=False)
    assert "svg" in html
    assert "rect" in html
