from pipeline.core.datatable import DataTable
from pipeline.clean.cleaners import (
    drop_nulls,
    fill_nulls,
    drop_duplicates,
    remove_outliers,
    coerce_types,
    strip_whitespace,
)
from pipeline.core.types import DataType


def test_drop_nulls_any():
    dt = DataTable.from_columns({"a": [1, None, 3], "b": [10, 20, None]})
    result = drop_nulls(dt)
    assert result.nrows == 1
    assert result.get_column("a") == [1]


def test_drop_nulls_all():
    dt = DataTable.from_columns({"a": [1, None, None], "b": [2, None, 3]})
    result = drop_nulls(dt, how="all")
    assert result.nrows == 2
    assert result.get_column("a") == [1, None]


def test_drop_nulls_specific_columns():
    dt = DataTable.from_columns({"a": [1, None, 3], "b": [10, None, None]})
    result = drop_nulls(dt, columns=["a"])
    assert result.nrows == 2


def test_fill_nulls_constant():
    dt = DataTable.from_columns({"a": [1, None, 3]})
    result = fill_nulls(dt, value=0)
    assert result.get_column("a") == [1, 0, 3]


def test_fill_nulls_mean():
    dt = DataTable.from_columns({"x": [1.0, None, 3.0]})
    result = fill_nulls(dt, strategy="mean")
    vals = result.get_column("x")
    assert vals[1] == 2.0


def test_fill_nulls_median():
    dt = DataTable.from_columns({"x": [10.0, None, 20.0, 30.0]})
    result = fill_nulls(dt, strategy="median")
    vals = result.get_column("x")
    assert vals[1] == 20.0


def test_fill_nulls_ffill():
    dt = DataTable.from_columns({"a": [1, None, None, 4]})
    result = fill_nulls(dt, strategy="ffill")
    assert result.get_column("a") == [1, 1, 1, 4]


def test_fill_nulls_bfill():
    dt = DataTable.from_columns({"a": [1, None, None, 4]})
    result = fill_nulls(dt, strategy="bfill")
    assert result.get_column("a") == [1, 4, 4, 4]


def test_drop_duplicates_no_columns():
    dt = DataTable.from_columns({"a": [1, 1, 2], "b": [10, 10, 20]})
    result = drop_duplicates(dt)
    assert result.nrows == 2


def test_drop_duplicates_specific_columns():
    dt = DataTable.from_columns({"a": [1, 1, 2], "b": [10, 20, 20]})
    result = drop_duplicates(dt, columns=["a"])
    assert result.nrows == 2


def test_remove_outliers_iqr():
    dt = DataTable.from_columns({"x": [1, 2, 3, 4, 100]})
    result = remove_outliers(dt, "x", method="iqr")
    assert result.nrows == 4
    assert 100 not in result.get_column("x")


def test_remove_outliers_zscore():
    dt = DataTable.from_columns({"x": [10, 12, 11, 13, 100]})
    result = remove_outliers(dt, "x", method="zscore", factor=1.5)
    assert result.nrows == 4


def test_coerce_types():
    dt = DataTable.from_columns({"a": ["1", "2", "3"], "b": ["1.5", "2.5", "3.5"]})
    result = coerce_types(dt, {"a": DataType.INTEGER, "b": DataType.FLOAT})
    assert result.get_column("a") == [1, 2, 3]
    assert result.get_column("b") == [1.5, 2.5, 3.5]


def test_strip_whitespace():
    dt = DataTable.from_columns({"a": [" hello ", "world  "], "b": ["foo", "  bar"]})
    result = strip_whitespace(dt)
    assert result.get_column("a") == ["hello", "world"]
    assert result.get_column("b") == ["foo", "bar"]


def test_remove_outliers_no_outliers():
    dt = DataTable.from_columns({"x": [1, 2, 3, 4, 5]})
    result = remove_outliers(dt, "x")
    assert result.nrows == 5


def test_drop_nulls_all_columns():
    dt = DataTable.from_columns({"a": [None, None], "b": [1, None]})
    result = drop_nulls(dt, how="all")
    assert result.nrows == 1
