import tempfile
import time

from pipeline.core.datatable import DataTable
from pipeline.persistence import PipelineStore


def test_save_and_load():
    store = PipelineStore(db_path=":memory:")
    dt = DataTable.from_columns({"name": ["Alice", "Bob"], "age": [30, 25]})
    store.save_dataset("people", dt)
    loaded = store.load_dataset("people")
    assert loaded is not None
    assert loaded.nrows == 2
    assert loaded.get_column("name") == ["Alice", "Bob"]
    store.close()


def test_list_datasets():
    store = PipelineStore(db_path=":memory:")
    store.save_dataset("a", DataTable.from_columns({"x": [1]}))
    store.save_dataset("b", DataTable.from_columns({"y": [2]}))
    datasets = store.list_datasets()
    assert len(datasets) == 2
    store.close()


def test_delete():
    store = PipelineStore(db_path=":memory:")
    store.save_dataset("tmp", DataTable.from_columns({"x": [1]}))
    assert store.delete_dataset("tmp") is True
    assert store.load_dataset("tmp") is None
    store.close()


def test_save_run():
    store = PipelineStore(db_path=":memory:")
    store.save_run("run1", "test", {"input": "x"}, "completed", {"rows": 5})
    runs = store.list_runs()
    assert len(runs) == 1
    store.close()


def test_record_export():
    store = PipelineStore(db_path=":memory:")
    store.record_export("test", "csv", "/tmp/test.csv", 100)
    store.close()


def test_empty_dataset():
    store = PipelineStore(db_path=":memory:")
    dt = DataTable()
    store.save_dataset("empty", dt)
    loaded = store.load_dataset("empty")
    assert loaded is not None
    assert loaded.nrows == 0
    store.close()
