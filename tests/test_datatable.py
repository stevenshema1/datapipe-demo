from pipeline.core.datatable import DataTable
from pipeline.core.types import DataType, Column, Schema


def test_create_from_columns():
    dt = DataTable.from_columns({"name": ["Alice", "Bob"], "age": [30, 25]})
    assert dt.nrows == 2
    assert dt.columns == ["name", "age"]
    assert dt.shape == (2, 2)


def test_create_empty():
    dt = DataTable()
    assert dt.nrows == 0
    assert dt.shape == (0, 0)


def test_get_column():
    dt = DataTable.from_columns({"x": [1, 2, 3]})
    assert dt.get_column("x") == [1, 2, 3]


def test_get_column_missing():
    dt = DataTable.from_columns({"a": [1]})
    try:
        dt.get_column("b")
        assert False
    except KeyError:
        pass


def test_set_column_new():
    dt = DataTable.from_columns({"a": [1, 2]})
    dt.set_column("b", [3, 4])
    assert dt.columns == ["a", "b"]
    assert dt.get_column("b") == [3, 4]


def test_set_column_existing():
    dt = DataTable.from_columns({"a": [1, 2]})
    dt.set_column("a", [10, 20])
    assert dt.get_column("a") == [10, 20]


def test_add_column():
    dt = DataTable.from_columns({"a": [1, 2]})
    dt.add_column("b", [3, 4])
    assert dt.get_column("b") == [3, 4]


def test_add_column_duplicate():
    dt = DataTable.from_columns({"a": [1]})
    try:
        dt.add_column("a", [2])
        assert False
    except ValueError:
        pass


def test_drop_column():
    dt = DataTable.from_columns({"a": [1], "b": [2]})
    dt.drop_column("a")
    assert dt.columns == ["b"]


def test_rename_column():
    dt = DataTable.from_columns({"old": [1, 2]})
    dt.rename_column("old", "new")
    assert dt.columns == ["new"]
    assert dt.get_column("new") == [1, 2]


def test_head():
    dt = DataTable.from_columns({"x": [1, 2, 3, 4, 5, 6]})
    h = dt.head(3)
    assert h.nrows == 3
    assert h.get_column("x") == [1, 2, 3]


def test_tail():
    dt = DataTable.from_columns({"x": [1, 2, 3, 4, 5, 6]})
    t = dt.tail(3)
    assert t.nrows == 3
    assert t.get_column("x") == [4, 5, 6]


def test_select():
    dt = DataTable.from_columns({"a": [1], "b": [2], "c": [3]})
    s = dt.select("a", "c")
    assert s.columns == ["a", "c"]


def test_filter():
    dt = DataTable.from_columns({"x": [1, 2, 3, 4], "y": [10, 20, 30, 40]})
    f = dt.filter(lambda r: r["x"] > 2)
    assert f.nrows == 2
    assert f.get_column("x") == [3, 4]


def test_sort_ascending():
    dt = DataTable.from_columns({"name": ["C", "A", "B"], "val": [3, 1, 2]})
    s = dt.sort("val")
    assert s.get_column("name") == ["A", "B", "C"]


def test_sort_descending():
    dt = DataTable.from_columns({"val": [1, 3, 2]})
    s = dt.sort("val", ascending=False)
    assert s.get_column("val") == [3, 2, 1]


def test_to_dicts():
    dt = DataTable.from_columns({"a": [1, 2], "b": [3, 4]})
    dicts = dt.to_dicts()
    assert dicts == [{"a": 1, "b": 3}, {"a": 2, "b": 4}]


def test_copy():
    dt = DataTable.from_columns({"x": [1, 2]})
    cp = dt.copy()
    cp.set_column("x", [3, 4])
    assert dt.get_column("x") == [1, 2]


def test_empty_table_ops():
    dt = DataTable()
    assert dt.head().nrows == 0
    assert dt.tail().nrows == 0
    assert dt.to_dicts() == []
