# Task 6: Fill Nulls Falsy Bug

## Bug
In `pipeline/config/pipeline_config.py`, line 100, the condition `if config.fill_nulls_value or config.fill_nulls_strategy:` uses Python truthiness. This means if `fill_nulls_value` is `0` (integer zero) or `False` (boolean false), the null-filling step is silently skipped even though the user explicitly requested it.

## File to Fix
`pipeline/config/pipeline_config.py` — The `run_pipeline_from_config` function, line 100.

## Expected Behavior
Null filling should be applied when `fill_nulls_value` is explicitly set, even if the value is falsy (0, False, empty string). Use `is not None` checks instead of truthiness.

## Steps
1. Run the test which sets `fill_nulls_value=0` and expects nulls to be filled with 0.
2. Fix the condition so the test passes.
3. Do not break any existing tests.
