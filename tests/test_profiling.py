from pipeline.core.datatable import DataTable
from pipeline.profiling.stats import (
    compute_skewness,
    compute_kurtosis,
    frequency_table,
    compute_quantiles,
    profile_dataset,
)


def test_compute_skewness_symmetric():
    vals = [1, 2, 3, 4, 5]
    skew = compute_skewness(vals)
    assert abs(skew) < 0.01


def test_compute_skewness_positive():
    vals = [1, 1, 1, 1, 100]
    skew = compute_skewness(vals)
    assert skew > 0


def test_compute_kurtosis():
    vals = [1, 2, 3, 4, 5]
    kurt = compute_kurtosis(vals)
    assert kurt is not None


def test_frequency_table():
    dt = DataTable.from_columns({"x": ["a", "b", "a", "c", "a"]})
    ft = frequency_table(dt, "x")
    assert ft["total"] == 5
    assert ft["unique_count"] == 3
    assert ft["frequencies"]["a"]["count"] == 3


def test_frequency_table_with_nulls():
    dt = DataTable.from_columns({"x": ["a", None, "a", None]})
    ft = frequency_table(dt, "x")
    assert ft["null_count"] == 2


def test_compute_quantiles():
    vals = [1, 2, 3, 4, 5, 6, 7, 8, 9, 10]
    q = compute_quantiles(vals)
    assert q[0.0] == 1
    assert q[0.5] == 5
    assert q[1.0] == 10


def test_profile_dataset():
    dt = DataTable.from_columns({"x": [1, 2, 3, 4, 5], "y": [10, 20, 30, 40, 50]})
    profile = profile_dataset(dt)
    assert profile.nrows == 2
    assert "skewness" in profile.columns
    assert "kurtosis" in profile.columns
