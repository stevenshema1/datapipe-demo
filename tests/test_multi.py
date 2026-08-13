import os
import tempfile

from pipeline.multi import DataLoader, batch_process, merge_files, file_summary
from pipeline.core.datatable import DataTable


def test_data_loader_csv():
    loader = DataLoader()
    csv_data = "a,b\n1,2\n3,4\n"
    with tempfile.NamedTemporaryFile(mode="w", suffix=".csv", delete=False) as f:
        f.write(csv_data)
        path = f.name
    try:
        dt = loader.load(path)
        assert dt.nrows == 2
        assert dt.columns == ["a", "b"]
    finally:
        os.unlink(path)


def test_data_loader_json():
    loader = DataLoader()
    json_data = '[{"x":1},{"x":2}]'
    with tempfile.NamedTemporaryFile(mode="w", suffix=".json", delete=False) as f:
        f.write(json_data)
        path = f.name
    try:
        dt = loader.load(path)
        assert dt.nrows == 2
        assert dt.get_column("x") == [1, 2]
    finally:
        os.unlink(path)


def test_merge_files_concat():
    dt1 = DataTable.from_columns({"a": [1, 2]})
    dt2 = DataTable.from_columns({"a": [3, 4]})
    import tempfile
    paths = []
    try:
        for i, dt in enumerate([dt1, dt2]):
            f = tempfile.NamedTemporaryFile(mode="w", suffix=".csv", delete=False)
            f.write(dt.to_csv())
            f.close()
            paths.append(f.name)
        result = merge_files(paths, how="concat")
        assert result.nrows == 4
        assert result.get_column("a") == [1, 2, 3, 4]
    finally:
        for p in paths:
            os.unlink(p)


def test_file_summary():
    csv_data = "a,b\n1,2\n3,4\n"
    with tempfile.NamedTemporaryFile(mode="w", suffix=".csv", delete=False) as f:
        f.write(csv_data)
        path = f.name
    try:
        summaries = file_summary([path])
        assert len(summaries) == 1
        assert summaries[0]["rows"] == 2
        assert summaries[0]["columns"] == 2
    finally:
        os.unlink(path)


def test_file_summary_missing():
    summaries = file_summary(["/nonexistent/file.csv"])
    assert len(summaries) == 1
    assert "error" in summaries[0]
