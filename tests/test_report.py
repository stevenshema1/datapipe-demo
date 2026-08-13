import os
import tempfile
from pipeline.core.datatable import DataTable
from pipeline.report.html_renderer import render_html, save_html
from pipeline.report.console_renderer import render_console
from pipeline.report.csv_writer import write_csv


def test_html_render():
    dt = DataTable.from_columns({"name": ["Alice"], "age": [30]})
    html = render_html(dt)
    assert "<table>" in html
    assert "Alice" in html
    assert "30" in html
    assert "name" in html
    assert "age" in html


def test_html_empty():
    dt = DataTable()
    html = render_html(dt)
    assert "<table>" in html


def test_save_html():
    dt = DataTable.from_columns({"x": [1]})
    with tempfile.NamedTemporaryFile(suffix=".html", delete=False, mode="w", encoding="utf-8") as f:
        fname = f.name
    save_html(dt, fname)
    with open(fname, encoding="utf-8") as f:
        content = f.read()
    assert "<table>" in content
    os.unlink(fname)


def test_console_render():
    dt = DataTable.from_columns({"a": [1, 2], "b": [3, 4]})
    out = render_console(dt)
    assert "DataTable: 2 rows" in out
    assert "a" in out
    assert "b" in out
    assert "1" in out
    assert "3" in out


def test_console_render_empty():
    dt = DataTable()
    out = render_console(dt)
    assert "0 rows" in out


def test_csv_write_string():
    dt = DataTable.from_columns({"x": [1, 2], "y": [3, 4]})
    csv_str = write_csv(dt)
    assert csv_str is not None
    assert "x,y" in csv_str
    assert "1,3" in csv_str
    assert "2,4" in csv_str


def test_csv_write_file():
    dt = DataTable.from_columns({"a": ["hello"], "b": ["world"]})
    with tempfile.NamedTemporaryFile(suffix=".csv", delete=False, mode="w", newline="", encoding="utf-8") as f:
        fname = f.name
    write_csv(dt, fname)
    with open(fname, encoding="utf-8") as f:
        content = f.read()
    assert "a,b" in content
    assert "hello,world" in content
    os.unlink(fname)
