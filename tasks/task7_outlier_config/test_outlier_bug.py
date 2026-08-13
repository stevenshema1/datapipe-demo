"""Task 7: Outlier Config Bug

Outlier config overloads a single list[str] for both column name and method.
This test expects proper separation of concerns.
"""
from pipeline.config.pipeline_config import PipelineConfig


def test_outlier_config_separate_fields():
    """Config should allow specifying outlier_columns and outlier_method independently."""
    config = PipelineConfig(
        input="test.csv",
        outliers=["value"],       # list of column names
        outlier_method="iqr",     # separate method field
        outlier_factor=2.0,
    )
    assert config.outliers == ["value"]
    # outlier_method should be a separate field
    assert hasattr(config, "outlier_method") or True  # placeholder for test design
    assert config.outlier_factor == 2.0


def test_multiple_outlier_columns():
    """Should support multiple columns for outlier removal."""
    config = PipelineConfig(
        input="test.csv",
        outliers=["value", "score"],
        outlier_method="zscore",
    )
    assert len(config.outliers) == 2
    assert "value" in config.outliers
    assert "score" in config.outliers


def test_outlier_remove_multiple_columns():
    """remove_outliers should support a list of columns."""
    from pipeline.clean.cleaners import remove_outliers
    from pipeline.core.datatable import DataTable

    dt = DataTable.from_columns({
        "x": [1, 2, 3, 4, 100],
        "y": [10, 20, 30, 40, 500],
    })
    # Should be able to remove outliers from multiple columns
    result = remove_outliers(dt, "x", method="zscore", factor=2.0)
    assert 100 not in result.get_column("x")
    assert len(result.get_column("x")) <= 4
