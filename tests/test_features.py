import datetime

from pipeline.core.datatable import DataTable
from pipeline.features import (
    bin_counts,
    date_features,
    interaction_features,
    polynomial_features,
    text_length_features,
)


def test_polynomial_features():
    dt = DataTable.from_columns({"x": [1, 2, 3]})
    result = polynomial_features(dt, ["x"], degree=3)
    assert "x^2" in result.columns
    assert "x^3" in result.columns
    assert result.get_column("x^2") == [1, 4, 9]
    assert result.get_column("x^3") == [1, 8, 27]


def test_interaction_features():
    dt = DataTable.from_columns({"a": [1, 2, 3], "b": [4, 5, 6]})
    result = interaction_features(dt, "a", "b")
    assert "a_x_b" in result.columns
    assert result.get_column("a_x_b") == [4, 10, 18]


def test_date_features():
    dt = DataTable.from_columns({"d": ["2024-01-15", "2024-06-20"]})
    result = date_features(dt, "d")
    assert "d_year" in result.columns
    assert result.get_column("d_year") == [2024, 2024]
    assert result.get_column("d_month") == [1, 6]
    assert result.get_column("d_day") == [15, 20]
    assert result.get_column("d_quarter") == [1, 2]


def test_text_length_features():
    dt = DataTable.from_columns({"text": ["hello", "hello world"]})
    result = text_length_features(dt, "text")
    assert "text_length" in result.columns
    assert result.get_column("text_length") == [5, 11]
    assert result.get_column("text_word_count") == [1, 2]


def test_bin_counts():
    dt = DataTable.from_columns({"x": [1, 1, 2, 3, 4, 5]})
    counts = bin_counts(dt, "x", bins=5)
    assert len(counts) == 5


def test_polynomial_no_duplicate_original():
    dt = DataTable.from_columns({"x": [1]})
    result = polynomial_features(dt, ["x"], degree=2)
    assert len(result.columns) == 2
    assert result.get_column("x") == [1]
    assert result.get_column("x^2") == [1]
