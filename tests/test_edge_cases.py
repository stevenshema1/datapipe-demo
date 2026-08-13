import io
import warnings

import pytest

from pipeline.clean.cleaners import drop_nulls
from pipeline.core.datatable import DataTable
from pipeline.ingest.csv_reader import read_csv
from pipeline.utils.edge_cases import check_empty_table, ensure_column_exists, ensure_numeric_column, safe_divide


def test_empty_table_warning():
    dt = DataTable()
    with warnings.catch_warnings(record=True) as w:
        warnings.simplefilter("always")
        check_empty_table(dt)
    assert len(w) > 0
    assert "empty" in str(w[0].message).lower()


def test_non_empty_no_warning():
    dt = DataTable.from_columns({"x": [1]})
    with warnings.catch_warnings(record=True) as w:
        warnings.simplefilter("always")
        check_empty_table(dt)
    empty_warnings = [x for x in w if "empty" in str(x.message).lower()]
    assert len(empty_warnings) == 0


def test_safe_divide_normal():
    assert safe_divide(10, 2) == 5.0


def test_safe_divide_zero():
    assert safe_divide(10, 0) == 0.0


def test_safe_divide_custom_default():
    assert safe_divide(10, 0, default=-1.0) == -1.0


def test_ensure_column_exists():
    dt = DataTable.from_columns({"a": [1]})
    ensure_column_exists(dt, "a")


def test_ensure_column_missing():
    dt = DataTable.from_columns({"a": [1]})
    with pytest.raises(ValueError, match="not found"):
        ensure_column_exists(dt, "b")


def test_ensure_numeric_column_ok():
    dt = DataTable.from_columns({"x": [1.0, 2.0]})
    ensure_numeric_column(dt, "x")


def test_ensure_numeric_column_fails():
    dt = DataTable.from_columns({"x": ["a", "b"]})
    with pytest.raises(ValueError, match="no numeric"):
        ensure_numeric_column(dt, "x")


def test_read_csv_all_null():
    buf = io.StringIO("a,b\nNA,NA\nnull,\n")
    table = read_csv(buf)
    assert table.nrows == 2


def test_csv_extra_columns_in_row():
    buf = io.StringIO("a,b\n1,2,3\n4,5\n")
    table = read_csv(buf)
    assert table.nrows == 2


def test_csv_single_column():
    buf = io.StringIO("val\n1\n2\n3\n")
    table = read_csv(buf)
    assert table.nrows == 3
    assert table.columns == ["val"]
