# Task 7: Outlier config forces awkward data structure

## Bug
`PipelineConfig` currently has a single `outliers` field typed as `list[str] | None`, but `run_pipeline_from_config` reads `config.outliers[0]` as the column name and `config.outliers[1]` as the detection method. This forces users to encode two semantically different pieces of information into a single flat list (e.g., `["column_name", "iqr"]`), which is confusing, error-prone, and violates the principle of separate concerns. There is no way to specify a method independently of the column list, and if `outliers` contains more than two entries the extras are silently ignored.

## Expected Behavior
`PipelineConfig` should have dedicated fields: `outlier_columns` for the list of column names to scan for outliers, and `outlier_method` for the detection algorithm. The old `outliers` field should continue to work for backward compatibility (single-column configs). When separate fields are used, every column in `outlier_columns` should be processed for outliers.

## Acceptance Criteria
- A config using the new `outlier_columns` and `outlier_method` fields processes outliers correctly
- Multiple columns in `outlier_columns` are all processed for outlier removal
