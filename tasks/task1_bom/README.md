# Task 1: BOM Encoding Bug

## Bug
When reading CSV files with a UTF-8 BOM (`\ufeff`) marker, the first column name is not stripped of the BOM prefix. For example, a column named `Name` becomes `\ufeffName` in the DataTable.

## File to Fix
`pipeline/ingest/csv_reader.py` — The `_parse_csv` function at line 35.

## Expected Behavior
Column names should be stripped of BOM markers so `\ufeffName` becomes `Name`.

## Steps
1. Run the test: it uses a CSV with a BOM marker and expects the first column to be `Name`.
2. Fix the code so the test passes.
3. Do not break any existing tests.
