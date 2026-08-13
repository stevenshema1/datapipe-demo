from __future__ import annotations

"""Tests for pipeline.utils.generators module."""

import pytest
from pipeline.utils.generators import (
    random_ints,
    random_floats,
    random_strings,
    random_choices,
    linear_series,
    sine_series,
    generate_table,
    sample_sales_data,
    sample_people_data,
    generate_csv,
    generate_json,
)


def test_random_ints():
    vals = random_ints(50, low=5, high=10, seed=42)
    assert len(vals) == 50
    assert all(5 <= v <= 10 for v in vals)


def test_random_ints_deterministic():
    v1 = random_ints(10, seed=123)
    v2 = random_ints(10, seed=123)
    assert v1 == v2


def test_random_floats():
    vals = random_floats(30, low=0.5, high=2.5, seed=99)
    assert len(vals) == 30
    assert all(0.5 <= v <= 2.5 for v in vals)


def test_random_strings():
    vals = random_strings(5, prefix="item", seed=1)
    assert vals == ["item_0", "item_1", "item_2", "item_3", "item_4"]


def test_random_choices():
    choices = ["a", "b", "c"]
    vals = random_choices(20, choices, seed=7)
    assert len(vals) == 20
    assert all(v in choices for v in vals)


def test_linear_series():
    series = linear_series(10, slope=2, intercept=1, noise=0, seed=0)
    assert len(series) == 10
    assert series[0] == 1.0
    assert series[5] == 11.0


def test_linear_series_with_noise():
    series = linear_series(100, slope=1, noise=0.5, seed=42)
    assert len(series) == 100


def test_sine_series():
    series = sine_series(50, amplitude=3, frequency=0.05, noise=0, seed=0)
    assert len(series) == 50
    assert abs(series[0]) <= 3


def test_generate_table():
    dt = generate_table(10, {"x": lambda n: list(range(n)), "y": lambda n: list(range(n))})
    assert dt.shape == (10, 2)
    assert "x" in dt.columns


def test_sample_sales_data():
    dt = sample_sales_data(50, seed=42)
    assert dt.shape == (50, 7)
    assert "product" in dt.columns
    assert "price" in dt.columns


def test_sample_people_data():
    dt = sample_people_data(30, seed=1)
    assert dt.shape == (30, 5)
    assert "first_name" in dt.columns
    assert "salary" in dt.columns


def test_generate_csv():
    csv_str = generate_csv(5, {"a": lambda n: list(range(n)), "b": lambda n: [x * 2 for x in range(n)]})
    assert csv_str.startswith("a,b")
    assert "3,6" in csv_str


def test_generate_json():
    json_str = generate_json(3, {"x": lambda n: list(range(n))})
    assert '"x"' in json_str
