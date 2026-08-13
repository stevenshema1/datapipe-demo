"""Task 5: Empty File Handling

Empty CSV files should raise a descriptive error instead of silently
returning an empty DataTable.
"""
import io
import tempfile

import pytest

from pipeline.ingest.csv_reader import read_csv


def test_empty_csv_raises_error():
    buf = io.StringIO("")
    with pytest.raises(ValueError, match="empty"):
        read_csv(buf)


def test_header_only_raises_error():
    buf = io.StringIO("Name,Age\n")
    with pytest.raises(ValueError, match="empty|no data"):
        read_csv(buf)


def test_non_empty_csv_still_works():
    buf = io.StringIO("Name,Age\nAlice,30\n")
    table = read_csv(buf)
    assert table.nrows == 1
    assert table.columns == ["Name", "Age"]


def test_file_empty_csv(tmp_path):
    f = tmp_path / "empty.csv"
    f.write_text("")
    with pytest.raises(ValueError, match="empty"):
        read_csv(str(f))
