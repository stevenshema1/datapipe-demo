from pipeline.core.datatable import DataTable
from pipeline.core.types import DataType


def test_sample():
    dt = DataTable.from_columns({"x": list(range(100))})
    s = dt.sample(n=10, seed=42)
    assert s.nrows == 10


def test_apply():
    dt = DataTable.from_columns({"x": [1, 2, 3]})
    result = dt.apply("x", lambda v: v * 2)
    assert result.get_column("x") == [2, 4, 6]


def test_map_column():
    dt = DataTable.from_columns({"status": ["a", "b", "c"]})
    result = dt.map_column("status", {"a": "active", "b": "blocked"}, default="unknown")
    assert result.get_column("status") == ["active", "blocked", "unknown"]


def test_replace():
    dt = DataTable.from_columns({"x": [1, 2, 3, 1]})
    result = dt.replace("x", 1, 99)
    assert result.get_column("x") == [99, 2, 3, 99]


def test_unique():
    dt = DataTable.from_columns({"x": [1, 2, 2, 3, 1]})
    assert dt.unique("x") == [1, 2, 3]


def test_value_counts():
    dt = DataTable.from_columns({"x": ["a", "b", "a", "c", "a"]})
    counts = dt.value_counts("x")
    assert counts["a"] == 3
    assert counts["b"] == 1


def test_astype():
    dt = DataTable.from_columns({"x": ["1", "2", "3"]})
    result = dt.astype("x", DataType.INTEGER)
    assert result.get_column("x") == [1, 2, 3]


def test_aggregation_shortcuts():
    dt = DataTable.from_columns({"x": [1, 2, 3, 4, 5]})
    assert dt.sum_col("x") == 15
    assert dt.mean_col("x") == 3.0
    assert dt.min_col("x") == 1
    assert dt.max_col("x") == 5
    assert dt.median_col("x") == 3.0


def test_idxmax_idxmin():
    dt = DataTable.from_columns({"x": [10, 5, 20, 3]})
    assert dt.idxmax("x") == 2
    assert dt.idxmin("x") == 3


def test_nlargest_nsmallest():
    dt = DataTable.from_columns({"x": [5, 1, 10, 3, 8]})
    assert dt.nlargest("x", 3).get_column("x") == [10, 8, 5]
    assert dt.nsmallest("x", 3).get_column("x") == [1, 3, 5]


def test_corr():
    dt = DataTable.from_columns({"a": [1, 2, 3], "b": [2, 4, 6]})
    assert abs(dt.corr("a", "b") - 1.0) < 1e-10


def test_isnull_notnull():
    dt = DataTable.from_columns({"x": [1, None, 3]})
    assert dt.isnull("x") == [False, True, False]
    assert dt.notnull("x") == [True, False, True]


def test_describe():
    dt = DataTable.from_columns({"x": [1, 2, 3]})
    desc = dt.describe()
    assert "x" in desc.get_column("column")
    assert 3 in desc.get_column("count")


def test_to_csv():
    dt = DataTable.from_columns({"a": [1, 2], "b": [3, 4]})
    csv_str = dt.to_csv()
    assert "a,b" in csv_str
    assert "1,3" in csv_str


def test_to_json():
    dt = DataTable.from_columns({"x": [1, 2], "y": [3, 4]})
    js = dt.to_json()
    assert '"x"' in js
    assert '"y"' in js


def test_to_markdown():
    dt = DataTable.from_columns({"x": [1, 2]})
    md = dt.to_markdown()
    assert "| x |" in md
    assert "| 1 |" in md


def test_concat():
    dt1 = DataTable.from_columns({"x": [1, 2], "y": [3, 4]})
    dt2 = DataTable.from_columns({"x": [5, 6], "y": [7, 8]})
    result = dt1.concat(dt2)
    assert result.nrows == 4
    assert result.get_column("x") == [1, 2, 5, 6]


def test_melt():
    dt = DataTable.from_columns({"id": [1, 2], "a": [10, 20], "b": [30, 40]})
    result = dt.melt(id_vars=["id"], value_vars=["a", "b"])
    assert result.nrows == 4


def test_getitem_str():
    dt = DataTable.from_columns({"x": [1, 2, 3]})
    assert dt["x"] == [1, 2, 3]


def test_getitem_int():
    dt = DataTable.from_columns({"x": [1, 2, 3], "y": [4, 5, 6]})
    row = dt[1]
    assert row["x"] == 2
    assert row["y"] == 5


def test_getitem_slice():
    dt = DataTable.from_columns({"x": [1, 2, 3, 4]})
    result = dt[1:3]
    assert result.nrows == 2


def test_len():
    dt = DataTable.from_columns({"x": [1, 2, 3]})
    assert len(dt) == 3


def test_pipe():
    dt = DataTable.from_columns({"x": [1, 2, 3]})
    result = dt.pipe(lambda t: DataTable.from_columns({"x": [v * 2 for v in t.get_column("x")]}))
    assert result.get_column("x") == [2, 4, 6]


def test_from_dicts_basic():
    rows = [{"name": "Alice", "age": 30}, {"name": "Bob", "age": 25}]
    dt = DataTable.from_dicts(rows)
    assert dt.nrows == 2
    assert dt.get_column("name") == ["Alice", "Bob"]


def test_from_dicts_empty():
    dt = DataTable.from_dicts([])
    assert dt.nrows == 0


def test_from_dicts_missing_keys():
    rows = [{"a": 1, "b": 2}, {"a": 3}]
    dt = DataTable.from_dicts(rows)
    assert dt.get_column("a") == [1, 3]
    assert dt.get_column("b") == [2, None]
