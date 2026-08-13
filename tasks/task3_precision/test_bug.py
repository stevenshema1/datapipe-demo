"""Task 3: Float Precision Breaks Pivot Table Column Keys"""
import json

from pipeline.analytics.aggregations import pivot_table
from pipeline.core.datatable import DataTable


def test_pivot_float_normalization():
    """Floats that differ only due to precision artifacts should collapse
    into a single column.  With buggy str() keys, 0.3 and 0.30000000000000004
    become separate columns, producing 5 columns instead of 4."""
    dt = DataTable.from_columns({
        "cat": ["A", "A", "B", "B"],
        "val": [0.3, 0.1 + 0.2, 0.5, 0.6],
        "count": [10, 20, 30, 40],
    })
    result = pivot_table(dt, "cat", "val", "count", aggfunc="sum")
    # Expected: 1 index col + 3 unique-value cols (0.3, 0.5, 0.6) = 4
    # Buggy:   1 index col + 4 unique-value cols = 5
    ncols = len(result.columns)
    assert ncols == 4, (
        f"Expected 4 columns (cat + 3 float groups), got {ncols}. "
        "Near-identical floats were not collapsed into a single column."
    )


def test_pivot_json_serialization():
    """Pivot result with precision-artifact float keys must still serialize
    to JSON with clean column names."""
    dt = DataTable.from_columns({
        "g": ["x", "x", "y"],
        "score": [0.1 + 0.2, 0.3, 0.5],
        "n": [1, 2, 3],
    })
    result = pivot_table(dt, "g", "score", "n", aggfunc="sum")
    json_str = result.to_json()
    parsed = json.loads(json_str)
    for col in result.columns:
        if col != "g":
            assert len(col) <= 10, (
                f"Column name '{col}' is too long — looks like a "
                "precision artifact was not cleaned up."
            )
