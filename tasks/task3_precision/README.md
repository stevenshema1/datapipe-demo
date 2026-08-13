# Task 3: Float Precision in Pivot Column Names

## Bug
In `pipeline/analytics/aggregations.py`, the `pivot_table` function at line 105 uses `str(cx)` as column names. For float values with floating-point precision differences (e.g., `1.1` vs `1.1000000000000001`), this can produce duplicate column names or unexpected column name truncation.

## File to Fix
`pipeline/analytics/aggregations.py` — The `pivot_table` function.

## Expected Behavior
Float values used as pivot column names should be normalized to avoid precision artifacts. Consider rounding or using a consistent key format.

## Steps
1. Run the test to see the precision issue.
2. Fix the code so the test passes.
3. Do not break any existing tests.
