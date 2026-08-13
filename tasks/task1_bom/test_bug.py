"""Task 1: BOM Encoding Artifact Breaks Downstream Pipeline"""
import io
import warnings

from pipeline.ingest.csv_reader import read_csv

BOM = "\ufeff"


def test_bom_column_name_stripped():
    csv_content = BOM + "Name,Age,City\nAlice,30,NYC\nBob,25,LA\n"
    buf = io.StringIO(csv_content)
    table = read_csv(buf)
    assert table.columns[0] == "Name", (
        f"Expected first column to be 'Name', got '{table.columns[0]}'. "
        "BOM marker was not stripped from the column name."
    )


def test_bom_data_not_affected():
    csv_content = BOM + "Name,Age,City\nAlice,30,NYC\nBob,25,LA\n"
    buf = io.StringIO(csv_content)
    table = read_csv(buf)
    assert table.get_column("Name") == ["Alice", "Bob"]
    assert table.get_column("Age") == ["30", "25"]


def test_no_bom_still_works():
    buf = io.StringIO("Name,Age\nX,1\nY,2\n")
    table = read_csv(buf)
    assert table.columns[0] == "Name"
