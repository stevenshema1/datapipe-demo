from pipeline.core.datatable import DataTable
from pipeline.utils.cache import DiskCache, MemoryCache, cache_key


def test_memory_cache():
    cache = MemoryCache(ttl=3600)
    dt = DataTable.from_columns({"x": [1, 2, 3]})
    key = "test123"
    assert not cache.has(key)
    cache.set(key, dt)
    assert cache.has(key)
    result = cache.get(key)
    assert result is not None
    assert result.get_column("x") == [1, 2, 3]


def test_memory_cache_expiry():
    cache = MemoryCache(ttl=0)
    dt = DataTable.from_columns({"x": [1]})
    cache.set("a", dt)
    import time
    time.sleep(0.01)
    assert not cache.has("a")
    assert cache.get("a") is None


def test_memory_cache_invalidate():
    cache = MemoryCache()
    cache.set("k", DataTable.from_columns({"a": [1]}))
    assert cache.has("k")
    cache.invalidate("k")
    assert not cache.has("k")


def test_disk_cache(tmp_path):
    cache = DiskCache(cache_dir=str(tmp_path / ".cache"), ttl=3600)
    dt = DataTable.from_columns({"y": [10, 20]})
    key = "disk_test"
    cache.set(key, dt)
    assert cache.has(key)
    result = cache.get(key)
    assert result is not None
    assert result.get_column("y") == [10, 20]


def test_disk_cache_clear(tmp_path):
    cache = DiskCache(cache_dir=str(tmp_path / ".cache2"))
    cache.set("a", DataTable.from_columns({"x": [1]}))
    cache.set("b", DataTable.from_columns({"y": [2]}))
    cache.clear()
    assert not cache.has("a")
    assert not cache.has("b")


def test_cache_key_deterministic():
    k1 = cache_key({"a": 1, "b": 2})
    k2 = cache_key({"b": 2, "a": 1})
    assert k1 == k2


def test_cache_key_different():
    k1 = cache_key({"a": 1})
    k2 = cache_key({"a": 2})
    assert k1 != k2
