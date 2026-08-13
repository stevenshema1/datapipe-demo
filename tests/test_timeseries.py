import math

from pipeline.core.datatable import DataTable
from pipeline.timeseries import (
    cumsum_column,
    diff_column,
    lag_column,
    resample_time,
    rolling_mean,
    rolling_std,
    rolling_sum,
)


def test_rolling_mean_basic():
    dt = DataTable.from_columns({"x": [1.0, 2.0, 3.0, 4.0, 5.0]})
    result = rolling_mean(dt, "x", window=3)
    assert math.isnan(result[0])
    assert math.isnan(result[1])
    assert result[2] == 2.0
    assert result[4] == 4.0


def test_rolling_sum():
    dt = DataTable.from_columns({"x": [1, 2, 3, 4]})
    result = rolling_sum(dt, "x", window=2)
    assert math.isnan(result[0])
    assert result[1] == 3
    assert result[2] == 5
    assert result[3] == 7


def test_rolling_std():
    dt = DataTable.from_columns({"x": [1.0, 2.0, 3.0]})
    result = rolling_std(dt, "x", window=3)
    assert math.isnan(result[0])
    assert math.isnan(result[1])
    assert result[2] > 0


def test_lag_column():
    dt = DataTable.from_columns({"x": [1, 2, 3, 4]})
    result = lag_column(dt, "x", periods=2, fill_value=0)
    assert result == [0, 0, 1, 2]


def test_diff_column():
    dt = DataTable.from_columns({"x": [10, 20, 30, 40]})
    result = diff_column(dt, "x", periods=1)
    assert result[0] is None
    assert result[1] == 10
    assert result[2] == 10
    assert result[3] == 10


def test_cumsum_column():
    dt = DataTable.from_columns({"x": [1, 2, 3, 4]})
    result = cumsum_column(dt, "x")
    assert result == [1, 3, 6, 10]


def test_resample_time():
    dt = DataTable.from_columns({
        "date": ["2024-01-01", "2024-01-01", "2024-01-02", "2024-01-03"],
        "val": [10, 20, 30, 40],
    })
    result = resample_time(dt, "date", "val", freq="D", agg="sum")
    assert result.nrows == 3
    assert result.get_column("val_sum") == [30, 30, 40]


def test_rolling_with_non_numeric():
    dt = DataTable.from_columns({"x": [1, None, 3, 4, 5]})
    result = rolling_mean(dt, "x", window=3, min_periods=2)
    assert len(result) == 5
