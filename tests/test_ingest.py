import io
import json
import tempfile

from pipeline.ingest.csv_reader import read_csv
from pipeline.ingest.json_reader import read_json


def test_read_csv_from_string():
    csv_data = "a,b,c\n1,2,3\n4,5,6\n"
    f = io.StringIO(csv_data)
    dt = read_csv(f)
    assert dt.nrows == 2
    assert dt.columns == ["a", "b", "c"]
    assert dt.get_column("a") == [1, 4]


def test_read_csv_no_header():
    csv_data = "1,2,3\n4,5,6\n"
    f = io.StringIO(csv_data)
    dt = read_csv(f, has_header=False)
    assert dt.nrows == 2
    assert dt.columns == ["col_0", "col_1", "col_2"]


def test_read_csv_skip_rows():
    csv_data = "garbage\nmeta\nx,y,z\n1,2,3\n"
    f = io.StringIO(csv_data)
    dt = read_csv(f, skip_rows=2)
    assert dt.nrows == 1
    assert dt.columns == ["x", "y", "z"]


def test_read_csv_empty():
    f = io.StringIO("")
    dt = read_csv(f)
    assert dt.nrows == 0


def test_read_csv_custom_delimiter():
    csv_data = "a|b\n1|2\n3|4\n"
    f = io.StringIO(csv_data)
    dt = read_csv(f, delimiter="|")
    assert dt.nrows == 2
    assert dt.get_column("a") == [1, 3]


def test_read_csv_blank_rows():
    csv_data = "a,b\n1,2\n\n3,4\n\n"
    f = io.StringIO(csv_data)
    dt = read_csv(f)
    assert dt.nrows == 2
    assert dt.get_column("a") == [1, 3]


def test_read_csv_null_values():
    csv_data = "a,b\nNA,2\n,null\n"
    f = io.StringIO(csv_data)
    dt = read_csv(f)
    vals = dt.get_column("a")
    assert vals[0] is None
    assert vals[1] is None


def test_read_json_records():
    data = [{"x": 1, "y": 2}, {"x": 3, "y": 4}]
    with tempfile.NamedTemporaryFile(mode="w", suffix=".json", delete=False, encoding="utf-8") as f:
        json.dump(data, f)
        fname = f.name
    dt = read_json(fname)
    assert dt.nrows == 2
    assert dt.get_column("x") == [1, 3]
    import os
    os.unlink(fname)


def test_read_json_columns():
    data = {"a": [1, 2], "b": [3, 4]}
    with tempfile.NamedTemporaryFile(mode="w", suffix=".json", delete=False, encoding="utf-8") as f:
        json.dump(data, f)
        fname = f.name
    dt = read_json(fname, orient="columns")
    assert dt.nrows == 2
    assert dt.get_column("a") == [1, 2]
    import os
    os.unlink(fname)


def test_read_json_empty():
    data = []
    with tempfile.NamedTemporaryFile(mode="w", suffix=".json", delete=False, encoding="utf-8") as f:
        json.dump(data, f)
        fname = f.name
    dt = read_json(fname)
    assert dt.nrows == 0
    import os
    os.unlink(fname)
