from __future__ import annotations

"""Tests for pipeline.validate.cross_validate module."""

import pytest
from pipeline.validate.cross_validate import kfold_split, train_test_split, stratified_split
from pipeline.core.datatable import DataTable


def test_kfold_split():
    dt = DataTable(data={"x": list(range(20))})
    folds = kfold_split(dt, n_folds=5, shuffle=False, seed=0)
    assert len(folds) == 5
    for train, test in folds:
        assert train.shape[0] + test.shape[0] == 20


def test_kfold_split_too_many_folds():
    dt = DataTable(data={"x": [1, 2, 3]})
    with pytest.raises(Exception):
        kfold_split(dt, n_folds=10)


def test_kfold_split_empty():
    dt = DataTable(data={"x": []})
    with pytest.raises(Exception):
        kfold_split(dt, n_folds=2)


def test_train_test_split():
    dt = DataTable(data={"x": list(range(100))})
    train, test = train_test_split(dt, test_size=0.2, shuffle=False, seed=0)
    assert train.shape[0] == 80
    assert test.shape[0] == 20


def test_train_test_split_deterministic():
    dt = DataTable(data={"x": list(range(50))})
    t1, _ = train_test_split(dt, test_size=0.3, seed=42)
    t2, _ = train_test_split(dt, test_size=0.3, seed=42)
    assert t1.get_column("x") == t2.get_column("x")


def test_train_test_split_invalid_size():
    dt = DataTable(data={"x": [1, 2, 3]})
    with pytest.raises(Exception):
        train_test_split(dt, test_size=0)


def test_stratified_split():
    dt = DataTable(data={"x": list(range(20)), "label": ["a"] * 10 + ["b"] * 10})
    train, test = stratified_split(dt, target_col="label", test_size=0.3, seed=0)
    assert train.shape[0] + test.shape[0] == 20
    train_labels = [v for v in train.get_column("label") if v is not None]
    test_labels = [v for v in test.get_column("label") if v is not None]
    assert "a" in train_labels
    assert "b" in train_labels
    assert "a" in test_labels
    assert "b" in test_labels


def test_stratified_split_missing_column():
    dt = DataTable(data={"x": [1, 2]})
    with pytest.raises(Exception):
        stratified_split(dt, target_col="missing", test_size=0.2)
