from __future__ import annotations

import math
import random
from typing import Any, Callable

from pipeline.core.datatable import DataTable
from pipeline.exceptions import ValidationError


def kfold_split(
    table: DataTable,
    n_folds: int = 5,
    shuffle: bool = True,
    seed: int | None = None,
) -> list[tuple[DataTable, DataTable]]:
    """Split a DataTable into k folds for cross-validation.

    Args:
        table: The DataTable to split.
        n_folds: Number of folds.
        shuffle: Whether to shuffle rows before splitting.
        seed: Random seed for reproducibility.

    Returns:
        A list of (train, test) tuples, one per fold.

    Raises:
        ValidationError: If n_folds < 2, n_folds > table.shape[0],
            or the table is empty.
    """
    n = table.shape[0]
    if n == 0:
        raise ValidationError("Cannot perform k-fold split on an empty table")
    if n_folds < 2:
        raise ValidationError("n_folds must be >= 2")
    if n_folds > n:
        raise ValidationError(f"n_folds ({n_folds}) cannot exceed row count ({n})")

    if seed is not None:
        random.seed(seed)

    indices = list(range(n))
    if shuffle:
        random.shuffle(indices)

    folds: list[tuple[DataTable, DataTable]] = []
    fold_size = n // n_folds
    remainder = n % n_folds

    start = 0
    for i in range(n_folds):
        current_fold_size = fold_size + (1 if i < remainder else 0)
        test_indices = indices[start:start + current_fold_size]
        train_indices = [idx for idx in indices if idx not in test_indices]
        start += current_fold_size

        train_rows = [table[idx] for idx in train_indices]
        test_rows = [table[idx] for idx in test_indices]

        train_dt = DataTable(data={col: [r[col] for r in train_rows] for col in table.columns}) if train_rows else DataTable(data={col: [] for col in table.columns})
        test_dt = DataTable(data={col: [r[col] for r in test_rows] for col in table.columns}) if test_rows else DataTable(data={col: [] for col in table.columns})
        folds.append((train_dt, test_dt))

    return folds


def train_test_split(
    table: DataTable,
    test_size: float = 0.2,
    shuffle: bool = True,
    seed: int | None = None,
) -> tuple[DataTable, DataTable]:
    """Split a DataTable into training and test sets.

    Args:
        table: The DataTable to split.
        test_size: Fraction of rows to use for testing (0 < test_size < 1).
        shuffle: Whether to shuffle rows before splitting.
        seed: Random seed for reproducibility.

    Returns:
        A (train, test) tuple of DataTables.

    Raises:
        ValidationError: If the table is empty or test_size is out of range.
    """
    n = table.shape[0]
    if n == 0:
        raise ValidationError("Cannot split an empty table")
    if not 0 < test_size < 1:
        raise ValidationError(f"test_size must be between 0 and 1, got {test_size}")

    if seed is not None:
        random.seed(seed)

    indices = list(range(n))
    if shuffle:
        random.shuffle(indices)

    split_idx = int(n * (1 - test_size))
    train_indices = indices[:split_idx]
    test_indices = indices[split_idx:]

    train_rows = [table[idx] for idx in train_indices]
    test_rows = [table[idx] for idx in test_indices]

    train_dt = DataTable(data={col: [r[col] for r in train_rows] for col in table.columns})
    test_dt = DataTable(data={col: [r[col] for r in test_rows] for col in table.columns})
    return train_dt, test_dt


def stratified_split(
    table: DataTable,
    target_col: str,
    test_size: float = 0.2,
    seed: int | None = None,
) -> tuple[DataTable, DataTable]:
    """Perform a stratified train/test split preserving class proportions.

    Args:
        table: The DataTable to split.
        target_col: Column name with class labels.
        test_size: Fraction of rows to use for testing.
        seed: Random seed for reproducibility.

    Returns:
        A (train, test) tuple of DataTables.

    Raises:
        ValidationError: If the column is not found or the table is empty.
    """
    if target_col not in table.columns:
        raise ValidationError(f"Column '{target_col}' not found")
    n = table.shape[0]
    if n == 0:
        raise ValidationError("Cannot split an empty table")

    if seed is not None:
        random.seed(seed)

    class_indices: dict[str, list[int]] = {}
    for idx in range(n):
        label = str(table[target_col][idx])
        class_indices.setdefault(label, []).append(idx)

    train_indices: list[int] = []
    test_indices: list[int] = []

    for label, idxs in class_indices.items():
        random.shuffle(idxs)
        split_point = int(len(idxs) * (1 - test_size))
        if split_point == 0:
            split_point = 1
        elif split_point == len(idxs):
            split_point = len(idxs) - 1
        train_indices.extend(idxs[:split_point])
        test_indices.extend(idxs[split_point:])

    random.shuffle(train_indices)
    random.shuffle(test_indices)

    train_rows = [table[idx] for idx in train_indices]
    test_rows = [table[idx] for idx in test_indices]

    train_dt = DataTable(data={col: [r[col] for r in train_rows] for col in table.columns})
    test_dt = DataTable(data={col: [r[col] for r in test_rows] for col in table.columns})
    return train_dt, test_dt


def cross_validate_score(
    table: DataTable,
    feature_cols: list[str],
    target_col: str,
    model_fn: Callable[[DataTable, str, list[str]], Any],
    score_fn: Callable[[DataTable, DataTable, str, list[str]], float],
    n_folds: int = 5,
    shuffle: bool = True,
    seed: int | None = None,
) -> dict[str, Any]:
    """Run k-fold cross-validation with a user-provided model and scoring function.

    Args:
        table: The DataTable containing data.
        feature_cols: Names of feature columns.
        target_col: Name of the target column.
        model_fn: A function that takes (train_table, target_col, feature_cols) and
            returns a fitted model object.
        score_fn: A function that takes (test_table, fitted_model, target_col,
            feature_cols) and returns a numeric score.
        n_folds: Number of folds.
        shuffle: Whether to shuffle before splitting.
        seed: Random seed for reproducibility.

    Returns:
        A dict with keys 'scores' (list of per-fold scores), 'mean', 'std', 'n_folds'.
    """
    folds = kfold_split(table, n_folds=n_folds, shuffle=shuffle, seed=seed)
    scores: list[float] = []

    for train_fold, test_fold in folds:
        model = model_fn(train_fold, target_col, feature_cols)
        score = score_fn(test_fold, model, target_col, feature_cols)
        scores.append(score)

    mean_score = sum(scores) / len(scores) if scores else 0.0
    std_score = math.sqrt(sum((s - mean_score) ** 2 for s in scores) / len(scores)) if len(scores) > 1 else 0.0

    return {
        "scores": scores,
        "mean": mean_score,
        "std": std_score,
        "n_folds": n_folds,
    }
