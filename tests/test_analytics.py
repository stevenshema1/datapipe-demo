from pipeline.core.datatable import DataTable
from pipeline.analytics.aggregations import group_by, aggregate, summarize, pivot_table


def test_group_by():
    dt = DataTable.from_columns({"g": ["a", "a", "b"], "v": [1, 2, 3]})
    groups = group_by(dt, ["g"])
    assert len(groups) == 2
    keys = [k for k, _ in groups]
    assert ("a",) in keys
    assert ("b",) in keys


def test_aggregate_sum():
    dt = DataTable.from_columns({"g": ["a", "a", "b"], "v": [10, 20, 30]})
    result = aggregate(dt, ["g"], {"sum_v": "sum"})
    sums = dict(zip(result.get_column("g"), result.get_column("sum_v")))
    assert sums["a"] == 30
    assert sums["b"] == 30


def test_aggregate_mean():
    dt = DataTable.from_columns({"g": ["a", "a", "b"], "v": [10, 20, 30]})
    result = aggregate(dt, ["g"], {"mean_v": "mean"})
    means = dict(zip(result.get_column("g"), result.get_column("mean_v")))
    assert means["a"] == 15.0
    assert means["b"] == 30.0


def test_aggregate_count():
    dt = DataTable.from_columns({"g": ["a", "a", "b"], "v": [1, 2, 3]})
    result = aggregate(dt, ["g"], {"count_v": "count"})
    counts = dict(zip(result.get_column("g"), result.get_column("count_v")))
    assert counts["a"] == 2
    assert counts["b"] == 1


def test_aggregate_min_max():
    dt = DataTable.from_columns({"g": ["a", "a", "b"], "v": [5, 15, 25]})
    result = aggregate(dt, ["g"], {"min_v": "min", "max_v": "max"})
    mins = dict(zip(result.get_column("g"), result.get_column("min_v")))
    maxs = dict(zip(result.get_column("g"), result.get_column("max_v")))
    assert mins["a"] == 5
    assert maxs["a"] == 15
    assert mins["b"] == 25
    assert maxs["b"] == 25


def test_summarize():
    dt = DataTable.from_columns({"x": [1, 2, 3], "y": [10, 20, 30]})
    s = summarize(dt)
    assert s.nrows == 2
    assert "column" in s.columns
    assert "mean" in s.columns
    assert "null_count" in s.columns


def test_summarize_with_nulls():
    dt = DataTable.from_columns({"x": [1, None, 3]})
    s = summarize(dt)
    null_count = dict(zip(s.get_column("column"), s.get_column("null_count")))
    assert null_count["x"] == 1


def test_pivot_table():
    dt = DataTable.from_columns({
        "region": ["N", "N", "S", "S"],
        "product": ["A", "B", "A", "B"],
        "sales": [100, 200, 150, 250],
    })
    pivot = pivot_table(dt, index="region", columns="product", values="sales", aggfunc="sum")
    assert "region" in pivot.columns
    assert pivot.nrows == 2
    n_sales = dict(zip(pivot.get_column("region"), pivot.get_column("A")))
    assert n_sales["N"] == 100
    assert n_sales["S"] == 150


def test_group_by_empty():
    dt = DataTable()
    groups = group_by(dt, ["x"])
    assert len(groups) == 0
