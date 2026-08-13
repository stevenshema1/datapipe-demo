"""Caching utilities for pipeline step outputs.

Provides DiskCache and MemoryCache backends supporting TTL-based
invalidation, plus a helper to derive cache keys from config dicts.
"""

from __future__ import annotations

import hashlib
import json
import os
import pickle
import time
from pathlib import Path
from typing import Any

from pipeline.core.datatable import DataTable


class CacheBackend:
    """Abstract base class for cache backends.

    Defines the interface for get/set/has/clear/invalidate operations
    on DataTable objects.
    """

    def get(self, key: str) -> DataTable | None:
        """Retrieve a cached DataTable by key.

        Args:
            key: The cache key.

        Returns:
            The cached DataTable if found and not expired, else None.
        """
        ...

    def set(self, key: str, value: DataTable) -> None:
        """Store a DataTable in the cache.

        Args:
            key: The cache key.
            value: The DataTable to cache.
        """
        ...

    def has(self, key: str) -> bool:
        """Check whether a key exists in the cache and is not expired.

        Args:
            key: The cache key.

        Returns:
            True if the key exists and is still valid.
        """
        ...

    def clear(self) -> None:
        """Remove all entries from the cache."""

        ...

    def invalidate(self, key: str) -> None:
        """Remove a single entry from the cache.

        Args:
            key: The cache key to remove.
        """
        ...


class DiskCache(CacheBackend):
    """On-disk cache backend using pickle serialization.

    Stores DataTable objects as ``.pkl`` files under a configurable
    directory. Entries older than *ttl* seconds are automatically
    invalidated on access.
    """

    def __init__(self, cache_dir: str = ".pipeline_cache", ttl: int = 3600):
        """Initialize the disk cache.

        Args:
            cache_dir: Directory to store pickle files (created if missing).
            ttl: Time-to-live in seconds (default 3600).
        """
        self.cache_dir = Path(cache_dir)
        self.ttl = ttl
        self.cache_dir.mkdir(parents=True, exist_ok=True)

    def _path(self, key: str) -> Path:
        return self.cache_dir / f"{key}.pkl"

    def get(self, key: str) -> DataTable | None:
        """Retrieve a cached DataTable from disk.

        Args:
            key: The cache key.

        Returns:
            The deserialized DataTable, or None if missing or expired.
        """
        path = self._path(key)
        if not path.exists():
            return None
        if time.time() - path.stat().st_mtime > self.ttl:
            self.invalidate(key)
            return None
        with open(path, "rb") as f:
            return pickle.load(f)

    def set(self, key: str, value: DataTable) -> None:
        """Persist a DataTable to disk.

        Args:
            key: The cache key.
            value: The DataTable to serialize.
        """
        path = self._path(key)
        with open(path, "wb") as f:
            pickle.dump(value, f)

    def has(self, key: str) -> bool:
        """Check whether a key exists on disk and is not expired.

        Args:
            key: The cache key.

        Returns:
            True if the pickle file exists and is within TTL.
        """
        path = self._path(key)
        if not path.exists():
            return False
        if time.time() - path.stat().st_mtime > self.ttl:
            self.invalidate(key)
            return False
        return True

    def clear(self) -> None:
        """Remove all cached pickle files from the cache directory."""
        for f in self.cache_dir.glob("*.pkl"):
            f.unlink()

    def invalidate(self, key: str) -> None:
        """Remove a single cached file by key.

        Args:
            key: The cache key to remove.
        """
        path = self._path(key)
        if path.exists():
            path.unlink()


class MemoryCache(CacheBackend):
    """In-memory cache backend using a dictionary.

    Stores DataTable objects in memory with TTL-based expiry. Entries
    older than *ttl* seconds are lazily removed on access.
    """

    def __init__(self, ttl: int = 3600):
        """Initialize the memory cache.

        Args:
            ttl: Time-to-live in seconds (default 3600).
        """
        self._store: dict[str, tuple[float, DataTable]] = {}
        self.ttl = ttl

    def get(self, key: str) -> DataTable | None:
        """Retrieve a cached DataTable from memory.

        Args:
            key: The cache key.

        Returns:
            The DataTable if present and not expired, else None.
        """
        entry = self._store.get(key)
        if entry is None:
            return None
        ts, table = entry
        if time.time() - ts > self.ttl:
            del self._store[key]
            return None
        return table

    def set(self, key: str, value: DataTable) -> None:
        """Store a DataTable in memory.

        Args:
            key: The cache key.
            value: The DataTable to cache.
        """
        self._store[key] = (time.time(), value)

    def has(self, key: str) -> bool:
        """Check whether a key exists in memory and is not expired.

        Args:
            key: The cache key.

        Returns:
            True if the key exists and is within TTL.
        """
        entry = self._store.get(key)
        if entry is None:
            return False
        ts, _ = entry
        if time.time() - ts > self.ttl:
            del self._store[key]
            return False
        return True

    def clear(self) -> None:
        """Remove all entries from the in-memory cache."""
        self._store.clear()

    def invalidate(self, key: str) -> None:
        """Remove a single entry from the in-memory cache.

        Args:
            key: The cache key to remove.
        """
        self._store.pop(key, None)


def cache_key(config: dict[str, Any]) -> str:
    """Derive a short deterministic cache key from a configuration dict.

    Args:
        config: A dictionary of configuration parameters.

    Returns:
        A 16-character hex string (first 16 chars of SHA-256 hash).
    """
    raw = json.dumps(config, sort_keys=True, default=str)
    return hashlib.sha256(raw.encode()).hexdigest()[:16]
