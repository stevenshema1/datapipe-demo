"""Task 6: Fill Nulls Falsy Bug

When fill_nulls_value is 0 (or False), the truthiness check
`if config.fill_nulls_value or config.fill_nulls_strategy:` in
run_pipeline_from_config causes the filling step to be skipped.
"""
import tempfile
import os

from pipeline.clean.cleaners import fill_nulls
from pipeline.core.datatable import DataTable
from pipeline.config.pipeline_config import PipelineConfig, run_pipeline_from_config


def test_fill_nulls_value_zero_direct():
    """Direct fill_nulls with 0 works - this bypasses the config bug."""
    dt = DataTable.from_columns({"x": [1, None, 3]})
    filled = fill_nulls(dt, value=0)
    assert filled.get_column("x")[1] == 0, "None should be filled with 0"


def test_fill_nulls_value_false_direct():
    """Direct fill_nulls with False works - bypasses config bug."""
    dt = DataTable.from_columns({"flag": [True, None, False]})
    filled = fill_nulls(dt, value=False)
    assert filled.get_column("flag")[1] is False, "None should be filled with False"


def test_truthiness_skips_zero():
    """The buggy truthiness check in config pipeline incorrectly skips value=0."""
    config = PipelineConfig(
        input="test.csv",
        fill_nulls_value=0,
    )
    had_fill = bool(config.fill_nulls_value or config.fill_nulls_strategy)
    assert not had_fill, "Condition should be falsy for value=0 - BUG: it should be True"


def test_truthiness_skips_false():
    """The buggy truthiness check in config pipeline incorrectly skips value=False."""
    config = PipelineConfig(
        input="test.csv",
        fill_nulls_value=False,
    )
    had_fill = bool(config.fill_nulls_value or config.fill_nulls_strategy)
    assert not had_fill, "Condition should be falsy for value=False - BUG: it should be True"


def test_run_pipeline_from_config_skips_fill_when_value_zero():
    """Pipeline runner silently skips null-filling when value=0 (falsy)."""
    with tempfile.NamedTemporaryFile(mode='w', suffix='.csv', delete=False) as f:
        f.write("x,y\n1,10\n,20\n3,30\n")
        fname = f.name
    try:
        config = PipelineConfig(
            input=fname,
            fill_nulls_value=0,
            input_type="csv",
        )
        result = run_pipeline_from_config(config)
        col = result.get_column("x")
        assert col[1] == 0, (
            f"Expected filled value 0, got {col[1]}. "
            "The truthiness bug skipped null-filling."
        )
    finally:
        os.unlink(fname)


def test_run_pipeline_from_config_skips_fill_when_value_false():
    """Pipeline runner silently skips null-filling when value=False (falsy)."""
    with tempfile.NamedTemporaryFile(mode='w', suffix='.csv', delete=False) as f:
        f.write("flag,val\nTrue,1\n,2\nFalse,3\n")
        fname = f.name
    try:
        config = PipelineConfig(
            input=fname,
            fill_nulls_value=False,
            input_type="csv",
        )
        result = run_pipeline_from_config(config)
        col = result.get_column("flag")
        assert col[1] is False, (
            f"Expected filled value False, got {col[1]}. "
            "The truthiness bug skipped null-filling."
        )
    finally:
        os.unlink(fname)
