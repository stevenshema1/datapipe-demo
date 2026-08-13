"""Task 3: Float Precision in Pivot Column Names

Float values used as pivot column names via str() can lose precision
or produce surprising column names.
"""
from pipeline.analytics.aggregations import pivot_table
from pipeline.core.datatable import DataTable


def test_pivot_float_precision():
    dt = DataTable.from_columns({
        "cat": ["A", "A", "B"],
        "val": [1.1, 1.1000000000000001, 2.0],
        "count": [10, 20, 30],
    })
    result = pivot_table(dt, "cat", "val", "count", aggfunc="sum")
    # If 1.1 and 1.1000000000000001 become the same key, both rows collapse
    assert "1.1" in result.columns, "Expected column '1.1' in pivot result"
    # There should be a column for each unique float value
    col_count = result.ncols
    assert col_count == 3, f"Expected 3 columns (cat + 2 float groups), got {col_count}"


def test_pivot_float_round_trip():
    dt = DataTable.from_columns({
        "g": ["x", "x", "y"],
        "score": [0.3333333333333333, 0.3333333333333334, 0.5],
        "n": [1, 2, 3],
    })
    result = pivot_table(dt, "g", "score", "n", aggfunc="sum")
    # Ensure float keys don't produce mangled column names
    for col in result.columns:
        if col != "g":
            float(col)  # should be parseable as float
