from pipeline.core.datatable import DataTable
from pipeline.stats import (
    correlation_matrix,
    covariance,
    describe_numeric,
    pearson_correlation,
    spearman_correlation,
    t_test_independent,
)


def test_pearson_perfect():
    x = [1.0, 2.0, 3.0, 4.0, 5.0]
    y = [2.0, 4.0, 6.0, 8.0, 10.0]
    assert abs(pearson_correlation(x, y) - 1.0) < 1e-10


def test_pearson_negative():
    x = [1, 2, 3, 4, 5]
    y = [5, 4, 3, 2, 1]
    assert abs(pearson_correlation(x, y) - (-1.0)) < 1e-10


def test_pearson_zero():
    x = [1, 2, 3, 4, 5]
    y = [0, 0, 0, 0, 0]
    assert pearson_correlation(x, y) == 0.0


def test_spearman_monotonic():
    x = [1, 2, 3, 4, 5]
    y = [10, 20, 30, 40, 50]
    assert abs(spearman_correlation(x, y) - 1.0) < 0.01


def test_covariance():
    x = [1, 2, 3, 4, 5]
    y = [2, 4, 6, 8, 10]
    assert covariance(x, y) > 0


def test_correlation_matrix():
    dt = DataTable.from_columns({"a": [1, 2, 3], "b": [4, 5, 6], "c": [7, 8, 9]})
    matrix = correlation_matrix(dt)
    assert "a" in matrix
    assert "b" in matrix
    assert "c" in matrix
    assert abs(matrix["a"]["b"] - 1.0) < 1e-10


def test_describe_numeric():
    dt = DataTable.from_columns({"x": [1, 2, 3, 4, 5]})
    desc = describe_numeric(dt, "x")
    assert desc["count"] == 5
    assert desc["mean"] == 3.0
    assert desc["min"] == 1
    assert desc["max"] == 5


def test_t_test_same():
    g1 = [1, 2, 3]
    g2 = [1, 2, 3]
    result = t_test_independent(g1, g2)
    assert abs(result["t_statistic"]) < 1e-10


def test_t_test_different():
    g1 = [1, 2, 3]
    g2 = [10, 20, 30]
    result = t_test_independent(g1, g2)
    assert result["t_statistic"] != 0
