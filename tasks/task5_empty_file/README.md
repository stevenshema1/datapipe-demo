# Task 5: Empty File Handling

## Bug
When reading an empty CSV file (no data rows, just a header or completely empty), `read_csv` returns an empty `DataTable` without raising any error or warning. The pipeline then continues processing silently, which can cause confusing downstream failures (e.g., null pointer on `None` columns, division by zero in analytics).

## File to Fix
`pipeline/ingest/csv_reader.py` — The `_parse_csv` function around lines 32–33.

## Expected Behavior
An empty CSV file should raise a meaningful `ValueError` with a message like "Empty CSV file: no data rows found".

## Steps
1. Run the test which reads an empty CSV and expects an error.
2. Fix the code so the test passes.
3. Do not break any existing tests that handle empty data legitimately.
