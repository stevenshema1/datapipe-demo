# Task 2: IQR Off-by-One Bug

## Bug
The `remove_outliers` function in `pipeline/clean/cleaners.py` calculates quartiles using integer division (`n // 4` and `(3 * n) // 4`) instead of proper interpolation. This produces incorrect bounds for datasets whose size is not divisible by 4.

## File to Fix
`pipeline/clean/cleaners.py` — The `remove_outliers` function at lines 107–108.

## Expected Behavior
Quartiles should be computed using proper statistical interpolation (e.g., using `statistics.quantiles`).

## Steps
1. Run the test: it compares the IQR outlier detection against the correct `statistics.quantiles` result.
2. Fix the function so the test passes.
3. Do not break any existing tests.
