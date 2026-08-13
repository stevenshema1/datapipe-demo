"""Task 1: BOM Encoding Bug

When a CSV file has a UTF-8 BOM (\ufeff) marker, the first column name
retains the BOM prefix. This test verifies the fix.
"""
import io

from pipeline.ingest.csv_reader import read_csv

BOM = "\ufeff"

csv_content = BOM + "Name,Age,City\nAlice,30,NYC\nBob,25,LA\n"


def test_bom_column_name_stripped():
    buf = io.StringIO(csv_content)
    table = read_csv(buf)
    assert table.columns[0] == "Name", f"Expected 'Name', got '{table.columns[0]}'"
    assert "\ufeff" not in table.columns[0], "BOM marker not stripped from column name"


def test_bom_data_not_affected():
    buf = io.StringIO(csv_content)
    table = read_csv(buf)
    assert table.get_column("Name") == ["Alice", "Bob"]
    assert table.get_column("Age") == ["30", "25"]


def test_no_bom_still_works():
    buf = io.StringIO("Name,Age\nX,1\nY,2\n")
    table = read_csv(buf)
    assert table.columns[0] == "Name"
