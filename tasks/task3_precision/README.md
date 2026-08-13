# Task 3: Float Precision Breaks Pivot Table Column Keys

## Bug

When a column used as the pivot "columns" argument contains float values that are mathematically equal but differ due to floating-point precision artifacts (e.g., `0.3` vs `0.1 + 0.2` which equals `0.30000000000000004`), the pivot table creates separate columns for each variant. This produces an incorrect number of columns — more than the actual number of distinct values.

Additionally, the mangled column names (containing full precision representations like `"0.30000000000000004"`) are problematic when the pivot result is serialized to JSON, since the overly long and semantically duplicate column names defeat the purpose of a clean data interchange format.

## Expected Behavior

- Float values that are equal within a reasonable precision tolerance should collapse into a single pivot column.
- The resulting DataTable should have the correct number of columns (one for each distinct normalized value, plus the index column).
- The pivot table result must be serializable to JSON with clean, parseable column names.

## Requirements

Fix the pivot column naming so that near-identical float values are treated as the same key. The number of columns in the pivot result should match the number of truly distinct values (after normalization), and `to_json()` should produce clean output.
