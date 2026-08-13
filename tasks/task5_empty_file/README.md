# Task 5: NaN values in group keys fragment into separate groups

## Bug

When a column used as a group-by key contains `float('nan')` values, the `group_by` function produces a separate group for each NaN row instead of collecting all NaN rows into a single group. This is because IEEE 754 defines `NaN != NaN`, so two tuples each containing NaN are never equal via tuple comparison, even when they should represent the same missing-key group.

This fragmentation silently propagates to `aggregate()` and `pivot_table()`, producing incorrect aggregation results and inflated group counts.

## Expected Behavior

All rows with NaN in a group-key column must be grouped together into a single group. The total number of groups must reflect the number of distinct actual values plus one group for NaN rows.

## Requirements

Fix the group key construction so that NaN values in key columns are treated as equivalent for grouping purposes. The total number of groups should be correct for datasets containing NaN key values.
