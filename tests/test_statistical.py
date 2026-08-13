from __future__ import annotations

"""Tests for pipeline.analytics.statistical module."""

import pytest
from pipeline.analytics.statistical import (
    describe_numeric,
    describe_categorical,
    cross_tabulation,
    chi_square_independence,
    anova_one_way,
)
from pipeline.core.datatable import DataTable


def test_describe_numeric():
    dt = DataTable(data={"x": [1, 2, 3, 4, 5]})
    desc = describe_numeric(dt, "x")
    assert desc["count"] == 5
    assert desc["mean"] == 3.0
    assert desc["min"] == 1.0
    assert desc["max"] == 5.0
    assert desc["median"] == 3.0


def test_describe_numeric_with_nulls():
    dt = DataTable(data={"x": [1, None, 3, None, 5]})
    desc = describe_numeric(dt, "x")
    assert desc["count"] == 3


def test_describe_numeric_missing_column():
    dt = DataTable(data={"x": [1, 2]})
    with pytest.raises(Exception):
        describe_numeric(dt, "y")


def test_describe_categorical():
    dt = DataTable(data={"cat": ["a", "b", "a", "c", "a"]})
    desc = describe_categorical(dt, "cat")
    assert desc["total"] == 5
    assert desc["unique"] == 3
    assert desc["null_count"] == 0
    assert ("a", 3) in desc["most_common"]


def test_describe_categorical_with_nulls():
    dt = DataTable(data={"cat": ["a", None, "b", None]})
    desc = describe_categorical(dt, "cat")
    assert desc["null_count"] == 2
    assert desc["unique"] == 2


def test_cross_tabulation():
    dt = DataTable(data={"row": ["x", "x", "y", "y"], "col": ["a", "b", "a", "b"]})
    ct = cross_tabulation(dt, "row", "col")
    assert ct["matrix"] == [[1.0, 1.0], [1.0, 1.0]]


def test_cross_tabulation_normalized():
    dt = DataTable(data={"r": ["x", "x", "y"], "c": ["a", "b", "a"]})
    ct = cross_tabulation(dt, "r", "c", normalize=True)
    total = sum(sum(row) for row in ct["matrix"])
    assert abs(total - 1.0) < 1e-10


def test_chi_square():
    dt = DataTable(data={"g": ["a", "a", "b", "b"], "v": ["x", "y", "x", "y"]})
    result = chi_square_independence(dt, "g", "v")
    assert "statistic" in result
    assert "p_value" in result
    assert result["degrees_of_freedom"] > 0


def test_chi_square_single_level():
    dt = DataTable(data={"g": ["a", "a", "a"], "v": ["x", "x", "x"]})
    result = chi_square_independence(dt, "g", "v")
    assert result["p_value"] == 1.0


def test_anova_one_way():
    dt = DataTable(data={"val": [1, 2, 3, 10, 11, 12], "grp": ["a", "a", "a", "b", "b", "b"]})
    result = anova_one_way(dt, "val", "grp")
    assert result["statistic"] > 0
    assert result["p_value"] < 0.05


def test_anova_one_way_single_group():
    dt = DataTable(data={"val": [1, 2, 3], "grp": ["a", "a", "a"]})
    result = anova_one_way(dt, "val", "grp")
    assert result["p_value"] == 1.0
