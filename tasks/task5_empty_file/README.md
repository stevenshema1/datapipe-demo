# Task 5: Empty data file crashes downstream pipeline

## Bug
When `read_csv` receives an empty file or a header-only CSV (no data rows), it silently returns an empty `DataTable` with 0 rows instead of reporting the problem. Downstream modules like profiling (division by zero on zero rows) and analytics (empty `group_by`) then crash with confusing, non-obvious errors that are hard to trace back to the real cause.

## Expected Behavior
The pipeline should detect the absence of data rows early and raise a clear `ValueError` with a descriptive message whenever the input CSV contains zero data rows. A completely empty file and a file that has only column headers but no data rows should both be rejected. A normal CSV with at least one data row should continue to work without any change.

## Acceptance Criteria
- An empty file raises `ValueError`
- A header-only CSV raises `ValueError`
- A normal CSV with data rows processes successfully
