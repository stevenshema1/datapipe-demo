from pipeline.core.datatable import DataTable
from pipeline.sampler.data_sampler import sample_rows, stratified_sample, random_sample


def test_sample_rows_default():
    dt = DataTable.from_columns({"x": list(range(100))})
    s = sample_rows(dt, n=10, seed=42)
    assert s.nrows == 10


def test_sample_rows_more_than_rows():
    dt = DataTable.from_columns({"x": [1, 2, 3]})
    s = sample_rows(dt, n=100)
    assert s.nrows == 3


def test_stratified_sample():
    dt = DataTable.from_columns({"g": ["a", "a", "a", "b", "b"], "v": [1, 2, 3, 4, 5]})
    s = stratified_sample(dt, "g", n=2, seed=42)
    assert s.nrows == 4


def test_random_sample_fraction():
    dt = DataTable.from_columns({"x": list(range(100))})
    s = random_sample(dt, fraction=0.1, seed=42)
    assert s.nrows == 10


def test_sample_preserves_columns():
    dt = DataTable.from_columns({"a": [1, 2, 3], "b": [4, 5, 6]})
    s = sample_rows(dt, n=2, seed=42)
    assert s.columns == ["a", "b"]
