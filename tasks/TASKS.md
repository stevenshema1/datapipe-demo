# Silver Submission Tasks

This directory contains 7 tasks for the Silver submission. Each task has a subtle bug that must be identified and fixed. Each task has its own Dockerfile and test suite.

## Tasks Overview

| # | Task | Bug | File to Fix | Test |
|---|------|-----|-------------|------|
| 1 | BOM Encoding | BOM marker `\ufeff` not stripped from first column name | `pipeline/ingest/csv_reader.py:35` | `task1_bom/test_bom_bug.py` |
| 2 | IQR Off-by-One | Quartiles use `n // 4` instead of proper interpolation | `pipeline/clean/cleaners.py:107-108` | `task2_iqr/test_iqr_bug.py` |
| 3 | Float Precision | `str(cx)` produces unstable pivot column names for floats | `pipeline/analytics/aggregations.py:105` | `task3_precision/test_precision_bug.py` |
| 4 | Schema Drift | Variable column counts in CSV rows silently padded/truncated | `pipeline/ingest/csv_reader.py:43-48` | `task4_schema_drift/test_schema_drift.py` |
| 5 | Empty File | Empty CSV returns empty DataTable instead of raising error | `pipeline/ingest/csv_reader.py:32-33` | `task5_empty_file/test_empty_bug.py` |
| 6 | Fill Nulls | Truthiness check skips null filling when value is `0` or `False` | `pipeline/config/pipeline_config.py:100` | `task6_fill_nulls/test_fill_bug.py` |
| 7 | Outlier Config | Overloaded list for column name + method in config | `pipeline/config/pipeline_config.py:106-107` | `task7_outlier_config/test_outlier_bug.py` |

## Running a Task

```bash
docker build -t task1 -f tasks/task1_bom/Dockerfile .
docker run task1
```
