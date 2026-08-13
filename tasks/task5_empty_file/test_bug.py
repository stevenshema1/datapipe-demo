"""Task 5: Empty data file crashes downstream pipeline.

Empty CSV content (no data rows) should raise ValueError instead of
silently returning a 0-row DataTable.
"""
import io

import pytest

from pipeline.ingest.csv_reader import read_csv


def test_completely_empty_file_raises_value_error():
    buf = io.StringIO("")
    with pytest.raises(ValueError):
        read_csv(buf)


def test_header_only_csv_raises_value_error():
    buf = io.StringIO("Name,Age\n")
    with pytest.raises(ValueError):
        read_csv(buf)


def test_normal_csv_with_data_works():
    buf = io.StringIO("Name,Age\nAlice,30\nBob,25\n")
    table = read_csv(buf)
    assert table.nrows == 2
    assert table.columns == ["Name", "Age"]
