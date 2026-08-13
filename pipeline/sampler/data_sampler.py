"""Random and stratified sampling utilities for DataTable.

Provides functions to extract row-level samples from a DataTable
using simple random sampling, stratified sampling by a column, or
random sampling by fraction.
"""

from __future__ import annotations

import random
from collections import defaultdict
from typing import Any

from pipeline.core.datatable import DataTable


def sample_rows(table: DataTable, n: int = 10, seed: int | None = None) -> DataTable:
    """Draw a simple random sample of *n* rows from *table*.

    Args:
        table: The DataTable to sample from.
        n: Number of rows to draw.  Defaults to 10.
        seed: Optional RNG seed for reproducibility.

    Returns:
        A new DataTable containing the sampled rows (in their
        original order).
    """
    if seed is not None:
        random.seed(seed)
    if n >= table.nrows:
        return table.copy()
    indices = sorted(random.sample(range(table.nrows), n))
    result: dict[str, list[Any]] = {c: [] for c in table.columns}
    for idx in indices:
        for c in table.columns:
            result[c].append(table.get_column(c)[idx])
    return DataTable(data=result)


def stratified_sample(
    table: DataTable,
    column: str,
    n: int = 5,
    seed: int | None = None,
) -> DataTable:
    """Draw a stratified sample by grouping rows on *column*.

    Up to *n* rows are taken from each group, ensuring that rare
    categories are represented in the sample.

    Args:
        table: The DataTable to sample from.
        column: Categorical column used to define strata.
        n: Maximum number of rows per stratum.  Defaults to 5.
        seed: Optional RNG seed for reproducibility.

    Returns:
        A new DataTable containing the sampled rows (in their
        original order).
    """
    if seed is not None:
        random.seed(seed)
    groups: dict[Any, list[int]] = defaultdict(list)
    for i, row in enumerate(table.iter_rows()):
        val = row[column]
        if val is not None:
            groups[val].append(i)
    selected: list[int] = []
    for _, indices in groups.items():
        k = min(n, len(indices))
        selected.extend(random.sample(indices, k))
    selected.sort()
    result: dict[str, list[Any]] = {c: [] for c in table.columns}
    for idx in selected:
        for c in table.columns:
            result[c].append(table.get_column(c)[idx])
    return DataTable(data=result)


def random_sample(table: DataTable, fraction: float = 0.1, seed: int | None = None) -> DataTable:
    """Draw a random sample by specifying a fraction of the rows.

    This is a convenience wrapper around :func:`sample_rows`.

    Args:
        table: The DataTable to sample from.
        fraction: Fraction of rows to include (0 < fraction <= 1).
            Defaults to 0.1.
        seed: Optional RNG seed for reproducibility.

    Returns:
        A new DataTable containing the sampled rows.
    """
    if seed is not None:
        random.seed(seed)
    n = max(1, int(table.nrows * fraction))
    return sample_rows(table, n=n)
