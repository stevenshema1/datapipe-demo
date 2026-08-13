# Task 4: Schema Drift Detection

## Bug
In `pipeline/ingest/csv_reader.py`, when a CSV row has a different number of columns than the header, the `_parse_csv` function silently pads shorter rows with empty strings and truncates longer rows. This means schema drift (e.g., extra columns, missing columns) goes completely undetected.

## File to Fix
`pipeline/ingest/csv_reader.py` — The `_parse_csv` function around lines 43–48.

## Expected Behavior
When a row has a different column count than expected, a warning should be raised (or a `ValueError` should be raised if strict mode is enabled). At minimum, log the discrepancy.

## Steps
1. Run the test which provides a CSV with a row that has extra columns.
2. Fix the code so that column count mismatches are detected and flagged.
3. Do not break any existing tests.
