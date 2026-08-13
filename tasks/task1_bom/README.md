# Task 1: BOM Encoding Artifact Breaks Downstream Pipeline

## Bug

When `read_csv` parses a CSV file that starts with a UTF-8 BOM (`\ufeff`), the first column name retains the BOM prefix. This means the column is named `\ufeffName` instead of `Name`. Any downstream code that tries to look up the column by its clean name (`"Name"`) will get a `KeyError`.

For example, profiling, analytics, and reporting modules that access the column as `table.get_column("Name")` will fail silently or crash because the actual column key is `"\ufeffName"`.

## Expected Behavior

- Column names in the parsed DataTable must be clean and free of BOM markers.
- Data values must not be affected by BOM handling.
- CSV files without a BOM must continue to work correctly.

## Requirements

Fix the code so that when a CSV file starts with a UTF-8 BOM, the first column name is stripped of the BOM prefix. All data rows must remain unchanged, and non-BOM CSVs must parse identically to before.
