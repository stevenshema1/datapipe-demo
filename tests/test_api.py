import json
from io import StringIO

from pipeline.api import PipelineAPIHandler
from pipeline.core.datatable import DataTable


class FakeWfile:
    def __init__(self):
        self.data = b""

    def write(self, b: bytes) -> int:
        self.data += b
        return len(b)


class FakeHandler(PipelineAPIHandler):
    def __init__(self):
        self.tables = {}
        self.sent_status = 200
        self.sent_headers = {}
        self.content_type = ""
        self.wfile = FakeWfile()
        self.path = "/"
        self.headers = {}
        self.rfile = StringIO()

    def send_response(self, status: int) -> None:
        self.sent_status = status

    def send_header(self, key: str, value: str) -> None:
        self.sent_headers[key] = value
        if key == "Content-Type":
            self.content_type = value

    def end_headers(self) -> None:
        pass


def test_health_response():
    fh = FakeHandler()
    fh._json_response({"status": "ok", "version": "1.0.0", "tables": 0})
    data = json.loads(fh.wfile.data)
    assert data["status"] == "ok"
    assert data["tables"] == 0


def test_tables_list():
    fh = FakeHandler()
    fh._json_response({"tables": ["alpha", "beta"]})
    data = json.loads(fh.wfile.data)
    assert data["tables"] == ["alpha", "beta"]


def test_not_found_status():
    fh = FakeHandler()
    fh._json_response({"error": "Not found"}, status=404)
    assert fh.sent_status == 404


def test_dashboard_renders():
    table = DataTable.from_columns({"x": [1, 2, 3]})
    handler = FakeHandler()
    handler.tables["t"] = table
    html = handler._render_dashboard()
    assert "Dashboard" in html
    assert "t" in html
    assert "3 rows" in html


def test_table_view():
    table = DataTable.from_columns({"name": ["Alice"], "age": [30]})
    handler = FakeHandler()
    handler.tables["people"] = table
    html = handler._render_table_view("people")
    assert "people" in html
    assert "Alice" in html


def test_delete_table():
    handler = FakeHandler()
    handler.tables["tmp"] = DataTable()
    del handler.tables["tmp"]
    assert "tmp" not in handler.tables


def test_html_response():
    fh = FakeHandler()
    fh._html_response("<h1>hello</h1>")
    assert "text/html" in fh.content_type


def test_dashboard_shows_stats():
    table = DataTable.from_columns({"x": [1, 2, 3], "y": [4, 5, 6]})
    handler = FakeHandler()
    handler.tables["stats_test"] = table
    html = handler._render_dashboard()
    assert "2 columns" in html or "2 total columns" in html or "2 cols" in html


def test_table_view_shows_null():
    table = DataTable.from_columns({"name": ["Alice"], "age": [None]})
    handler = FakeHandler()
    handler.tables["null_test"] = table
    html = handler._render_table_view("null_test")
    assert "NULL" in html


def test_parse_query():
    handler = FakeHandler()
    handler.path = "/api/chart?table=t&column=x"
    qs = handler._parse_query()
    assert qs["table"] == "t"
    assert qs["column"] == "x"


def test_parse_query_no_qs():
    handler = FakeHandler()
    handler.path = "/api/health"
    qs = handler._parse_query()
    assert qs == {}


def test_static_file_not_found():
    handler = FakeHandler()
    handler.path = "/static/nonexistent.css"
    handler._serve_static("/static/nonexistent.css")
    assert handler.sent_status == 404
