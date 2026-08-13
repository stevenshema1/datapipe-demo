# Task 7: Outlier Config Bug

## Bug
In `pipeline/config/pipeline_config.py`, line 106–107, the `remove_outliers` is called with `config.outliers[0]` as the column name and `config.outliers[1]` as the method. But `outliers` is typed as `list[str] | None` and is meant to be a list of column names. Using `config.outliers[1]` as method forces users to structure their config awkwardly (e.g., `outliers: ["column_name", "iqr"]`), and `list[str]` means the method will be a string from the list rather than a proper option.

## File to Fix
`pipeline/config/pipeline_config.py` — The `run_pipeline_from_config` function, lines 106–107.

## Expected Behavior
The outlier configuration should have separate typed fields (e.g., `outlier_columns: list[str]`, `outlier_method: str`) instead of overloading a single list. Or at minimum, the list should be `list[str]` and the method should come from `config.outlier_method`.

## Steps
1. Run the test which checks that the config properly separates column names from method.
2. Fix the code so the test passes.
3. Do not break any existing tests.
