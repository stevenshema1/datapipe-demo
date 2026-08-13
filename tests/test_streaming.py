import tempfile

from pipeline.core.datatable import DataTable
from pipeline.streaming import CSVStreamReader, JSONStreamReader, ChunkedProcessor


def test_csv_stream_reader():
    csv_content = "a,b\n1,2\n3,4\n5,6\n"
    f = tempfile.NamedTemporaryFile(mode="w", suffix=".csv", delete=False, encoding="utf-8")
    f.write(csv_content)
    f.close()
    reader = CSVStreamReader(f.name, chunk_size=2)
    chunks = list(reader)
    assert len(chunks) == 2
    assert chunks[0].nrows == 2
    assert chunks[1].nrows == 1


def test_csv_stream_reader_empty():
    f = tempfile.NamedTemporaryFile(mode="w", suffix=".csv", delete=False, encoding="utf-8")
    f.write("a,b\n")
    f.close()
    reader = CSVStreamReader(f.name)
    chunks = list(reader)
    assert len(chunks) == 0


def test_csv_stream_process():
    csv_content = "x\n1\n2\n3\n4\n"
    f = tempfile.NamedTemporaryFile(mode="w", suffix=".csv", delete=False, encoding="utf-8")
    f.write(csv_content)
    f.close()
    reader = CSVStreamReader(f.name, chunk_size=2)
    result = reader.process(lambda t: DataTable.from_columns({"x": [v * 2 for v in t.get_column("x")]}))
    assert result.get_column("x") == [2, 4, 6, 8]


def test_json_stream_reader():
    import json
    records = [{"a": 1, "b": 2}, {"a": 3, "b": 4}]
    f = tempfile.NamedTemporaryFile(mode="w", suffix=".json", delete=False, encoding="utf-8")
    json.dump(records, f)
    f.close()
    reader = JSONStreamReader(f.name, chunk_size=1)
    chunks = list(reader)
    assert len(chunks) == 2
    assert chunks[0].nrows == 1


def test_chunked_processor():
    proc = ChunkedProcessor(chunk_size=2)
    dt = DataTable.from_columns({"x": [1, 2, 3, 4, 5]})
    proc.add(dt)
    assert len(proc._chunks) == 3


def test_chunked_processor_map():
    proc = ChunkedProcessor(chunk_size=2)
    proc.add(DataTable.from_columns({"x": [1, 2, 3, 4]}))
    result = proc.map(lambda t: DataTable.from_columns({"x": [v * 2 for v in t.get_column("x")]}))
    assert result.get_column("x") == [2, 4, 6, 8]


def test_chunked_processor_reduce():
    proc = ChunkedProcessor(chunk_size=2)
    proc.add(DataTable.from_columns({"x": [1, 2, 3, 4]}))
    max_dt = DataTable.from_columns({"x": [0]})
    result = proc.reduce(
        lambda a, b: DataTable.from_columns({"x": [max(a.get_column("x")[0], max(b.get_column("x")))]}),
        initial=max_dt,
    )
    assert result.get_column("x")[0] == 4


def test_chunked_clear():
    proc = ChunkedProcessor()
    proc.add(DataTable.from_columns({"x": [1]}))
    proc.clear()
    assert len(proc._chunks) == 0
