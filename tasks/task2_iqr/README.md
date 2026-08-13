# Task 2: IQR Quartile Boundary Error

## Bug

The `remove_outliers` function computes quartile boundaries Q1 and Q3 using integer division on the sorted data. For datasets whose size is not a multiple of 4, this produces different (incorrect) bounds than proper statistical interpolation. As a result, values that should be considered within the normal range are incorrectly flagged as outliers and removed.

## Expected Behavior

- Quartiles should be computed using proper interpolation (e.g., as `statistics.quantiles` does), so that the IQR-based outlier detection correctly includes borderline values that are within the expected range.
- Clear outliers (e.g., extreme values far outside the distribution) must still be correctly identified and removed.

## Requirements

Fix the quartile calculation so that for a dataset where the correct upper bound is higher than the buggy upper bound, a value that falls between the two bounds is correctly kept (not removed). No existing outlier-detection behavior for clear outliers should change.
