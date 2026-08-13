# Silver Submission Tasks

Seven tasks covering encoding, statistics, precision, schema drift, NaN semantics, config logic, and API design. Each task has a subtle bug that an agent must identify and fix. Tests are split into **fail_to_pass** (should fail without fix) and **pass_to_pass** (should always pass).

## Task Overview

| # | Task | Bug Symptom | Test |
|---|------|-------------|------|
| 1 | BOM Encoding | Downstream column lookups fail with `KeyError` when CSV has BOM marker | `task1_bom/test_bug.py` |
| 2 | IQR Off-by-One | Valid values incorrectly flagged as outliers for certain dataset sizes | `task2_iqr/test_bug.py` |
| 3 | Float Precision | Pivot table produces duplicate or mangled column names from float keys | `task3_precision/test_bug.py` |
| 4 | Schema Drift | CSV rows with extra/missing columns silently corrupt data | `task4_schema_drift/test_bug.py` |
| 5 | NaN Group Keys | Rows with NaN in the group-by key produce extra groups instead of one | `task5_empty_file/test_bug.py` |
| 6 | Fill Nulls Falsy | Config pipeline silently skips null-filling when value is falsy | `task6_fill_nulls/test_bug.py` |
| 7 | Outlier Config | Config forces two different config values into a single list | `task7_outlier_config/test_bug.py` |

## Running a Task

```bash
docker build -t task1 -f tasks/task1_bom/Dockerfile .
docker run task1
```

## Verifying Locally

```bash
python -m pytest tasks/task1_bom/ -v
```
