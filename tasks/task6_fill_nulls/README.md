# Task 6: Config pipeline silently skips null-filling for falsy values

## Bug
When a user configures null-filling through the config pipeline (e.g., a JSON config file or by constructing a `PipelineConfig` directly), the condition that decides whether to apply the fill step uses Python truthiness. If `fill_nulls_value` is set to `0` (integer zero) or `False` — both perfectly valid fill values — the condition evaluates to falsy and the entire null-filling step is silently skipped. The user sees no error, warning, or indication that their explicit configuration was ignored. Direct calls to `fill_nulls()` work correctly for any value; the bug only affects the `run_pipeline_from_config` code path.

## Expected Behavior
Null-filling must be applied whenever `fill_nulls_value` or `fill_nulls_strategy` is explicitly provided, regardless of whether the value is truthy or falsy. A value of `0` should fill nulls with `0`, and a value of `False` should fill nulls with `False`. Non-falsy values should continue to work as before.

## Acceptance Criteria
- `fill_nulls_value=0` through the config pipeline fills nulls with 0
- `fill_nulls_value=False` through the config pipeline fills nulls with False
- A non-falsy `fill_nulls_value` (e.g., 42) still works
