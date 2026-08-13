from pipeline.core.datatable import DataTable
from pipeline.core.types import DataType


def test_from_records():
    dt = DataTable.from_records([[1, 2], [3, 4]], ["a", "b"])
    assert dt.nrows == 2
    assert dt.columns == ["a", "b"]
    assert dt.get_column("a") == [1, 3]


def test_get_dtypes():
    dt = DataTable.from_columns({"x": [1, 2], "y": ["a", "b"]})
    dtypes = dt.get_dtypes()
    assert dtypes["x"] == "integer"
    assert dtypes["y"] == "string"


def test_info():
    dt = DataTable.from_columns({"name": ["Alice"], "age": [30]})
    info = dt.info()
    assert "1 rows" in info
    assert "name" in info
    assert "age" in info


def test_memory_usage():
    dt = DataTable.from_columns({"x": [1, 2, 3]})
    assert dt.memory_usage() > 0


def test_sample_frac():
    dt = DataTable.from_columns({"x": list(range(100))})
    s = dt.sample_frac(0.1, seed=42)
    assert s.nrows == 10


def test_where():
    dt = DataTable.from_columns({"x": [1, 2, 3, 4, 5]})
    result = dt.where("x", lambda v: v > 2, other=0)
    assert result.get_column("x") == [0, 0, 3, 4, 5]


def test_clip():
    dt = DataTable.from_columns({"x": [1, 5, 10, 15]})
    result = dt.clip("x", lower=3, upper=12)
    assert result.get_column("x") == [3, 5, 10, 12]


def test_clip_lower_only():
    dt = DataTable.from_columns({"x": [1, 5, 10]})
    result = dt.clip("x", lower=4)
    assert result.get_column("x") == [4, 5, 10]


def test_abs_col():
    dt = DataTable.from_columns({"x": [-3, 0, 5, -8]})
    result = dt.abs_col("x")
    assert result.get_column("x") == [3, 0, 5, 8]


def test_cumsum():
    dt = DataTable.from_columns({"x": [1, 2, 3, 4]})
    result = dt.cumsum("x")
    assert result.get_column("x") == [1, 3, 6, 10]


def test_cumsum_with_nulls():
    dt = DataTable.from_columns({"x": [1, None, 3]})
    result = dt.cumsum("x")
    assert result.get_column("x") == [1, 1, 4]


def test_cummin():
    dt = DataTable.from_columns({"x": [3, 1, 4, 1, 5]})
    result = dt.cummin("x")
    assert result.get_column("x") == [3, 1, 1, 1, 1]


def test_cummax():
    dt = DataTable.from_columns({"x": [1, 3, 2, 5, 4]})
    result = dt.cummax("x")
    assert result.get_column("x") == [1, 3, 3, 5, 5]


def test_pct_change():
    dt = DataTable.from_columns({"x": [100, 110, 121]})
    result = dt.pct_change("x")
    vals = result.get_column("x")
    assert vals[0] is None
    assert abs(vals[1] - 0.1) < 0.001
    assert abs(vals[2] - 0.1) < 0.001


def test_rank():
    dt = DataTable.from_columns({"x": [3, 1, 4, 1, 5]})
    result = dt.rank("x")
    vals = result.get_column("x")
    assert abs(vals[0] - 3.0) < 0.001
    assert abs(vals[1] - 1.5) < 0.001
    assert abs(vals[2] - 4.0) < 0.001
    assert abs(vals[3] - 1.5) < 0.001
    assert abs(vals[4] - 5.0) < 0.001


def test_shift():
    dt = DataTable.from_columns({"x": [1, 2, 3, 4]})
    result = dt.shift("x", periods=1)
    assert result.get_column("x") == [None, 1, 2, 3]


def test_shift_negative():
    dt = DataTable.from_columns({"x": [1, 2, 3, 4]})
    result = dt.shift("x", periods=-1)
    assert result.get_column("x") == [2, 3, 4, None]


def test_diff():
    dt = DataTable.from_columns({"x": [10, 15, 25, 40]})
    result = dt.diff("x")
    vals = result.get_column("x")
    assert vals[0] is None
    assert vals[1] == 5
    assert vals[2] == 10
    assert vals[3] == 15


def test_rolling_mean():
    dt = DataTable.from_columns({"x": [1, 2, 3, 4, 5]})
    import statistics
    result = dt.rolling("x", window=3, func=statistics.mean)
    vals = result.get_column("x")
    assert abs(vals[0] - 1.0) < 0.001
    assert abs(vals[1] - 1.5) < 0.001
    assert abs(vals[2] - 2.0) < 0.001
    assert abs(vals[4] - 4.0) < 0.001


def test_rolling_sum():
    dt = DataTable.from_columns({"x": [1, 2, 3, 4]})
    result = dt.rolling("x", window=2, func=sum)
    assert result.get_column("x") == [1, 3, 5, 7]


def test_is_in():
    dt = DataTable.from_columns({"x": [1, 2, 3, 4, 5]})
    result = dt.is_in("x", [2, 4])
    assert result.nrows == 2
    assert result.get_column("x") == [2, 4]


def test_between():
    dt = DataTable.from_columns({"x": [1, 2, 3, 4, 5]})
    result = dt.between("x", 2, 4)
    assert result.nrows == 3
    assert result.get_column("x") == [2, 3, 4]


def test_drop_duplicates_column():
    dt = DataTable.from_columns({"x": [1, 1, 2, 2, 3], "y": [10, 20, 30, 40, 50]})
    result = dt.drop_duplicates("x")
    assert result.nrows == 3
    assert result.get_column("x") == [1, 2, 3]


def test_drop_duplicates_all():
    dt = DataTable.from_columns({"x": [1, 1, 2], "y": [10, 10, 30]})
    result = dt.drop_duplicates()
    assert result.nrows == 2


def test_rename_columns():
    dt = DataTable.from_columns({"old": [1, 2], "cool": [3, 4]})
    result = dt.rename_columns({"old": "new", "cool": "warm"})
    assert result.columns == ["new", "warm"]


def test_rename():
    dt = DataTable.from_columns({"a": [1]})
    result = dt.rename("a", "b")
    assert result.columns == ["b"]
    assert result.get_column("b") == [1]
