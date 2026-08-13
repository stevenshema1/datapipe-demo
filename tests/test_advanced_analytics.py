import math

from pipeline.analytics.advanced import (
    exponential_moving_average,
    forecast_linear,
    kmeans_cluster,
    linear_regression,
    outlier_detection_iqr,
    simple_moving_average,
    zscore_normalize,
)
from pipeline.core.datatable import DataTable


def test_sma():
    result = simple_moving_average([1, 2, 3, 4, 5], window=3)
    assert math.isnan(result[0])
    assert result[2] == 2.0
    assert result[4] == 4.0


def test_ema():
    result = exponential_moving_average([1, 2, 3], alpha=0.5)
    assert len(result) == 3
    assert result[0] == 1.0


def test_linear_regression_perfect():
    result = linear_regression([1, 2, 3], [2, 4, 6])
    assert abs(result["slope"] - 2.0) < 1e-10
    assert abs(result["r_squared"] - 1.0) < 1e-10


def test_linear_regression_insufficient():
    result = linear_regression([1], [2])
    assert result["slope"] == 0.0


def test_forecast_linear():
    dt = DataTable.from_columns({"x": [1, 2, 3], "y": [2, 4, 6]})
    result = forecast_linear(dt, "x", "y", steps=2)
    assert result.nrows == 5
    assert "y_forecast" in result.columns


def test_kmeans_basic():
    dt = DataTable.from_columns({"x": [1, 1, 10, 10], "y": [1, 2, 10, 11]})
    result = kmeans_cluster(dt, ["x", "y"], k=2)
    assert "cluster" in result.columns
    labels = result.get_column("cluster")
    assert labels[0] == labels[1]
    assert labels[2] == labels[3]


def test_kmeans_single_cluster():
    dt = DataTable.from_columns({"x": [1, 2, 3]})
    result = kmeans_cluster(dt, ["x"], k=1)
    assert result.get_column("cluster") == [0, 0, 0]


def test_outlier_detection():
    dt = DataTable.from_columns({"x": [1, 2, 3, 4, 100]})
    result = outlier_detection_iqr(dt, "x")
    assert "is_outlier" in result.columns
    outliers = result.get_column("is_outlier")
    assert outliers[-1] is True


def test_zscore_normalize():
    dt = DataTable.from_columns({"x": [1, 2, 3, 4, 5]})
    result = zscore_normalize(dt, "x")
    assert "x_zscore" in result.columns
    zscores = result.get_column("x_zscore")
    assert abs(sum(zscores)) < 1e-10
