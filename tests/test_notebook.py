from __future__ import annotations

"""Tests for pipeline.report.notebook module."""

import json
import tempfile
import os
import pytest
from pipeline.report.notebook import generate_notebook, save_notebook, datatable_to_notebook_code
from pipeline.core.datatable import DataTable


def test_datatable_to_notebook_code():
    dt = DataTable(data={"x": [1, 2, 3], "y": ["a", "b", "c"]})
    code = datatable_to_notebook_code(dt, "mydata")
    assert "DataTable" in code
    assert "mydata" in code
    assert '"x"' in code
    assert '"y"' in code


def test_generate_notebook_structure():
    dt = DataTable(data={"a": [1, 2], "b": [3, 4]})
    nb = generate_notebook(dt, title="Test NB", author="tester")
    assert nb["nbformat"] == 4
    assert len(nb["cells"]) > 3
    assert any("Test NB" in "".join(c["source"]) for c in nb["cells"])


def test_generate_notebook_no_profile():
    dt = DataTable(data={"x": [1, 2, 3]})
    nb = generate_notebook(dt, include_profile=False, include_stats=False)
    cell_sources = ["".join(c["source"]) for c in nb["cells"]]
    combined = " ".join(cell_sources)
    assert "profile_dataset" not in combined
    assert "describe" not in combined


def test_generate_notebook_with_profile():
    dt = DataTable(data={"x": [1, 2, 3]})
    nb = generate_notebook(dt, include_profile=True)
    cell_sources = ["".join(c["source"]) for c in nb["cells"]]
    combined = " ".join(cell_sources)
    assert "profile_dataset" in combined


def test_save_notebook():
    dt = DataTable(data={"col": [1, 2, 3]})
    with tempfile.NamedTemporaryFile(suffix=".ipynb", delete=False) as f:
        fname = f.name
    try:
        result = save_notebook(dt, fname, title="Saved NB")
        assert result == fname
        with open(fname, encoding="utf-8") as f:
            content = json.load(f)
        assert content["nbformat"] == 4
        assert "Saved NB" in "".join("".join(c["source"]) for c in content["cells"])
    finally:
        os.unlink(fname)
