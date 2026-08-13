# Task 4: Schema Drift Silently Corrupts Data

## Bug

When `read_csv` encounters a row whose number of columns differs from the header row, it silently pads short rows with empty strings and truncates long rows. No warning is raised, so data corruption caused by schema drift (extra or missing fields) goes completely undetected.

A CSV file with inconsistent column counts across rows indicates a data quality problem that should be surfaced immediately.

## Expected Behavior

- When a row has more columns than the header, a standard Python warning should be issued so the caller is aware of extra data being silently dropped.
- When a row has fewer columns than the header, a warning should be issued so the caller is aware of missing fields being silently padded.
- A well-formed CSV with consistent column counts must produce no warnings.

## Requirements

Fix the CSV parsing logic so that mismatched column counts issue a Python warning. Normal CSVs must not produce any warnings.
