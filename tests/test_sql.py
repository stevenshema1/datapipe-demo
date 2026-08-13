from pipeline.core.datatable import DataTable
from pipeline.sql import query_dataframe, join_tables, filter_sql, deduplicate_sql


def test_query_basic():
    dt = DataTable.from_columns({"name": ["Alice", "Bob"], "age": [30, 25]})
    result = query_dataframe(dt, "SELECT * FROM _data WHERE age > 25")
    assert result.nrows == 1
    assert result.get_column("name")[0] == "Alice"


def test_query_all():
    dt = DataTable.from_columns({"x": [1, 2, 3]})
    result = query_dataframe(dt, "SELECT * FROM _data")
    assert result.nrows == 3


def test_query_aggregate():
    dt = DataTable.from_columns({"val": [10, 20, 30]})
    result = query_dataframe(dt, "SELECT SUM(val) as total FROM _data")
    assert result.get_column("total")[0] == 60


def test_join_inner():
    left = DataTable.from_columns({"id": [1, 2, 3], "name": ["A", "B", "C"]})
    right = DataTable.from_columns({"id": [1, 2, 4], "score": [90, 80, 70]})
    result = join_tables(left, right, "id")
    assert result.nrows == 2
    assert "name" in result.columns
    assert "score" in result.columns


def test_join_left():
    left = DataTable.from_columns({"id": [1, 2], "name": ["A", "B"]})
    right = DataTable.from_columns({"id": [1, 3], "score": [90, 80]})
    result = join_tables(left, right, "id", how="left")
    assert result.nrows == 2


def test_filter_sql():
    dt = DataTable.from_columns({"x": [1, 2, 3, 4], "y": ["a", "b", "c", "d"]})
    result = filter_sql(dt, "x > 2")
    assert result.nrows == 2
    assert result.get_column("x")[0] == 3


def test_deduplicate_sql():
    dt = DataTable.from_columns({"a": [1, 1, 2, 2], "b": [10, 10, 20, 20]})
    result = deduplicate_sql(dt, ["a", "b"])
    assert result.nrows == 2


def test_empty_query():
    dt = DataTable()
    result = query_dataframe(dt, "SELECT * FROM _data")
    result2 = filter_sql(dt, "1=1")
    assert result.nrows == 0
    assert result2.nrows == 0
