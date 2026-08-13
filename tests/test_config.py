import json
import tempfile

from pipeline.config.pipeline_config import PipelineConfig, run_pipeline_from_config


def test_run_pipeline_from_config():
    config = PipelineConfig(
        input="sample_data/sales.csv",
        input_type="csv",
        drop_nulls=[],
        group_by=["region"],
        agg={"sum_units": "sum"},
    )
    result = run_pipeline_from_config(config)
    assert result.nrows > 0
    assert "region" in result.columns
    assert "sum_units" in result.columns


def test_config_from_file():
    cfg = {
        "input": "sample_data/sales.csv",
        "input_type": "csv",
        "drop_nulls": [],
        "group_by": ["category"],
        "agg": {"sum_units": "sum", "mean_price": "mean"},
    }
    with tempfile.NamedTemporaryFile(mode="w", suffix=".json", delete=False, encoding="utf-8") as f:
        json.dump(cfg, f)
        fname = f.name
    import os
    try:
        result = run_pipeline_from_config(PipelineConfig(**cfg))
        assert result.nrows > 0
    finally:
        os.unlink(fname)
