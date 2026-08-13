# Task 7: Outlier config conflates column selection and method selection

## Bug

`PipelineConfig` currently encodes both the outlier column name and detection method inside a single flat list (e.g., `["col_name", "iqr"]`). This forces two semantically unrelated pieces of information into one field, making the configuration confusing and error-prone. There is no way to specify a method independently of the column list, and if the list contains more than two entries, extras are silently ignored.

## Expected Behavior

The configuration should allow specifying which columns to scan for outliers and which detection method to use as separate, dedicated concerns. When multiple columns are listed, each should be independently processed for outlier removal.

## Requirements

Refactor `PipelineConfig` so that column selection and method selection are independent. Every listed column must have outliers removed from it. The new fields must be accessible both when constructing `PipelineConfig` programmatically and when loading it from a JSON config file.
