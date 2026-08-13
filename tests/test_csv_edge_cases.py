from pipeline.ingest.csv_reader import read_csv, write_csv
from pipeline.core.datatable import DataTable
import io


def test_read_csv_basic():
    csv_data = "a,b\n1,2\n3,4\n"
    dt = read_csv(io.StringIO(csv_data))
    assert dt.nrows == 2
    assert dt.columns == ["a", "b"]


def test_read_csv_no_header():
    csv_data = "1,2\n3,4\n"
    dt = read_csv(io.StringIO(csv_data), has_header=False)
    assert dt.nrows == 2
    assert dt.columns == ["col_0", "col_1"]


def test_read_csv_skip_rows():
    csv_data = "skip\nskip\na,b\n1,2\n"
    dt = read_csv(io.StringIO(csv_data), skip_rows=2)
    assert dt.nrows == 1
    assert dt.get_column("a") == [1]


def test_read_csv_null_values():
    csv_data = "a,b\nNA,2\n1,NULL\n"
    dt = read_csv(io.StringIO(csv_data), null_values={"NA", "NULL"})
    assert dt.get_column("a") == [None, 1]


def test_read_csv_max_rows():
    csv_data = "x\n1\n2\n3\n4\n5\n"
    dt = read_csv(io.StringIO(csv_data), max_rows=3)
    assert dt.nrows == 2


def test_read_csv_strip():
    csv_data = "a, b\n 1 , 2 \n"
    dt = read_csv(io.StringIO(csv_data), strip_whitespace=True)
    assert dt.get_column("a") == [1]
    assert dt.get_column("b") == [2]


def test_read_csv_empty():
    dt = read_csv(io.StringIO(""))
    assert dt.nrows == 0


def test_read_csv_header_only():
    dt = read_csv(io.StringIO("a,b\n"))
    assert dt.nrows == 0


def test_write_csv_string():
    dt = DataTable.from_columns({"x": [1, 2], "y": [3, 4]})
    result = write_csv(dt, io.StringIO())
    assert "x,y" in result
    assert "1,3" in result


def test_write_csv_nulls():
    dt = DataTable.from_columns({"x": [1, None], "y": [3, 4]})
    result = write_csv(dt, io.StringIO(), null_representation="NULL")
    assert "NULL" in result


def test_read_extra_columns():
    csv_data = "a,b\n1,2,3\n4,5,6\n"
    dt = read_csv(io.StringIO(csv_data))
    assert dt.nrows == 2
    assert dt.columns == ["a", "b"]


def test_read_fewer_columns():
    csv_data = "a,b,c\n1,2\n3,4,5\n"
    dt = read_csv(io.StringIO(csv_data))
    assert dt.nrows == 2
    vals = dt.get_column("c")
    assert vals[1] == 5
