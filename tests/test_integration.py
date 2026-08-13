import os
import subprocess
import sys

from pipeline.clean.cleaners import drop_nulls, fill_nulls
from pipeline.core.datatable import DataTable
from pipeline.ingest.csv_reader import read_csv
from pipeline.ingest.json_reader import read_json
from pipeline.report.html_renderer import save_html


def test_end_to_end_csv_to_html():
    result = subprocess.run(
        [sys.executable, "-m", "pipeline.cli", "run", "sample_data/sales.csv", "--drop-nulls", "--summary"],
        capture_output=True, text=True, check=False,
    )
    assert result.returncode == 0
    assert "DataTable" in result.stdout
    assert "region" in result.stdout or "North" in result.stdout


def test_end_to_end_json_profile():
    table = read_json("sample_data/employees.json")
    assert table.nrows == 7
    assert "name" in table.columns
    assert "salary" in table.columns


def test_end_to_end_clean_pipeline():
    dt = DataTable.from_columns({
        "name": ["A", "B", None, "D"],
        "value": [1, None, 3, 4],
    })
    cleaned = drop_nulls(dt)
    filled = fill_nulls(dt, strategy="ffill")
    assert cleaned.nrows == 2
    assert filled.get_column("name")[2] == "B"


def test_end_to_end_html_generation():
    dt = DataTable.from_columns({"x": [1, 2, 3], "y": [4, 5, 6]})
    import tempfile
    with tempfile.NamedTemporaryFile(suffix=".html", delete=False) as f:
        fname = f.name
    try:
        save_html(dt, fname, title="Test Report")
        with open(fname, encoding="utf-8") as f:
            content = f.read()
        assert "Test Report" in content
        assert "<table>" in content
        assert "1" in content
    finally:
        os.unlink(fname)


def test_dockerfile_exists():
    assert os.path.exists("Dockerfile")
    task_files = [
        "tasks/task1_bom/Dockerfile",
        "tasks/task2_iqr/Dockerfile",
        "tasks/task3_precision/Dockerfile",
        "tasks/task4_schema_drift/Dockerfile",
        "tasks/task5_empty_file/Dockerfile",
        "tasks/task6_fill_nulls/Dockerfile",
        "tasks/task7_outlier_config/Dockerfile",
    ]
    for tf in task_files:
        assert os.path.exists(tf), f"Missing: {tf}"
    with open("Dockerfile") as f:
        content = f.read()
    assert "FROM" in content
    assert "pip install" in content


def test_dockerfile_size():
    size = os.path.getsize("Dockerfile")
    assert size <= 20480, f"Dockerfile too large: {size} bytes (max 20480)"
    with open("Dockerfile") as f:
        lines = f.readlines()
    assert len(lines) <= 200, f"Dockerfile has {len(lines)} lines (max 200)"


def test_pipeline_config_load():
    from pipeline.config.pipeline_config import PipelineConfig
    config = PipelineConfig.load("sample_data/pipeline_config.json")
    assert config.input == "sample_data/sales.csv"
    assert config.group_by == ["region"]


def test_cli_subcommands_help():
    result = subprocess.run(
        [sys.executable, "-m", "pipeline.cli", "--help"],
        capture_output=True, text=True, check=False,
    )
    assert result.returncode == 0
    assert "run" in result.stdout
    assert "profile" in result.stdout or "validate" in result.stdout
