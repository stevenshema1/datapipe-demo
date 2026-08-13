"""Task 6: Config pipeline silently skips null-filling for falsy values.

The truthiness check in run_pipeline_from_config skips filling when
fill_nulls_value is 0 or False. These tests exercise the config
pipeline path to expose the bug.
"""
import os
import tempfile

from pipeline.config.pipeline_config import PipelineConfig, run_pipeline_from_config


def test_fill_nulls_value_zero_through_config():
    with tempfile.NamedTemporaryFile(mode="w", suffix=".csv", delete=False) as f:
        f.write("x,y\n1,10\n,20\n3,30\n")
        fname = f.name
    try:
        config = PipelineConfig(
            input=fname,
            input_type="csv",
            fill_nulls_value=0,
        )
        result = run_pipeline_from_config(config)
        col = result.get_column("x")
        assert col[1] == 0, f"Expected 0, got {col[1]}"
    finally:
        os.unlink(fname)


def test_fill_nulls_value_false_through_config():
    with tempfile.NamedTemporaryFile(mode="w", suffix=".csv", delete=False) as f:
        f.write("flag,val\nTrue,1\n,2\nFalse,3\n")
        fname = f.name
    try:
        config = PipelineConfig(
            input=fname,
            input_type="csv",
            fill_nulls_value=False,
        )
        result = run_pipeline_from_config(config)
        col = result.get_column("flag")
        assert col[1] is False, f"Expected False, got {col[1]}"
    finally:
        os.unlink(fname)


def test_fill_nulls_non_falsy_value_still_works():
    with tempfile.NamedTemporaryFile(mode="w", suffix=".csv", delete=False) as f:
        f.write("x,y\n1,10\n,20\n3,30\n")
        fname = f.name
    try:
        config = PipelineConfig(
            input=fname,
            input_type="csv",
            fill_nulls_value=42,
        )
        result = run_pipeline_from_config(config)
        col = result.get_column("x")
        assert col[1] == 42, f"Expected 42, got {col[1]}"
    finally:
        os.unlink(fname)
