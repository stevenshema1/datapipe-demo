"""Task 7: Outlier config forces awkward data structure.

PipelineConfig should have separate outlier_columns and outlier_method
fields instead of overloading a single list for both purposes.
"""
import os
import tempfile

from pipeline.config.pipeline_config import PipelineConfig, run_pipeline_from_config


def test_explicit_outlier_columns_and_method():
    with tempfile.NamedTemporaryFile(mode="w", suffix=".csv", delete=False) as f:
        f.write("value\n1\n2\n3\n100\n4\n5\n")
        fname = f.name
    try:
        config = PipelineConfig(
            input=fname,
            input_type="csv",
            outlier_columns=["value"],
            outlier_method="iqr",
        )
        result = run_pipeline_from_config(config)
        assert 100 not in result.get_column("value")
    finally:
        os.unlink(fname)


def test_multiple_outlier_columns():
    with tempfile.NamedTemporaryFile(mode="w", suffix=".csv", delete=False) as f:
        f.write("x,y\n1,10\n2,20\n3,30\n100,500\n4,40\n5,50\n")
        fname = f.name
    try:
        config = PipelineConfig(
            input=fname,
            input_type="csv",
            outlier_columns=["x", "y"],
            outlier_method="zscore",
        )
        result = run_pipeline_from_config(config)
        assert 100 not in result.get_column("x")
        assert 500 not in result.get_column("y")
    finally:
        os.unlink(fname)
