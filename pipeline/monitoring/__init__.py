"""Monitoring, health checks, and metrics collection for the pipeline.

Provides HealthRegistry, PipelineMonitor, and MetricsCollector to track
system health, operational metrics, and DataTable observations.
"""

from __future__ import annotations

import json
import time
from dataclasses import dataclass, field
from datetime import datetime
from typing import Any, Callable

from pipeline.core.datatable import DataTable


@dataclass
class HealthCheck:
    """Result of a single health check execution.

    Attributes:
        name: Check identifier.
        status: "ok" or "error".
        message: Human-readable detail.
        duration_ms: Execution time in milliseconds.
        timestamp: Unix timestamp of the check.
    """
    name: str = ""
    status: str = "ok"
    message: str = ""
    duration_ms: float = 0.0
    timestamp: float = field(default_factory=time.time)


HealthCheckFunc = Callable[[], HealthCheck]


class HealthRegistry:
    """Registry of named health-check functions with execution and history.

    Supports running individual checks or all registered checks, and
    returns a summary with aggregate status counts.
    """

    def __init__(self):
        """Initialize an empty health registry."""
        self._checks: dict[str, HealthCheckFunc] = {}
        self._history: list[HealthCheck] = []

    def register(self, name: str, func: HealthCheckFunc) -> None:
        """Register a health-check function by name.

        Args:
            name: Unique check name.
            func: A zero-argument callable returning a HealthCheck.
        """
        self._checks[name] = func

    def run_check(self, name: str) -> HealthCheck:
        """Execute a single registered health check.

        Args:
            name: Name of the check to run.

        Returns:
            A HealthCheck with execution duration and result.
        """
        func = self._checks.get(name)
        if not func:
            return HealthCheck(name=name, status="error", message=f"No check registered: {name}")
        start = time.time()
        try:
            result = func()
            result.duration_ms = (time.time() - start) * 1000
            self._history.append(result)
            return result
        except Exception as e:
            hc = HealthCheck(name=name, status="error", message=str(e), duration_ms=(time.time() - start) * 1000)
            self._history.append(hc)
            return hc

    def run_all(self) -> list[HealthCheck]:
        """Execute all registered health checks.

        Returns:
            List of HealthCheck results.
        """
        return [self.run_check(name) for name in self._checks]

    def get_history(self, limit: int = 100) -> list[HealthCheck]:
        """Return the most recent health check results.

        Args:
            limit: Maximum number of history entries.

        Returns:
            List of HealthCheck objects.
        """
        return self._history[-limit:]

    def summary(self) -> dict[str, Any]:
        """Run all checks and return an aggregate summary.

        Returns:
            Dict with total, ok, error counts and per-check details.
        """
        results = self.run_all()
        return {
            "total": len(results),
            "ok": sum(1 for r in results if r.status == "ok"),
            "error": sum(1 for r in results if r.status == "error"),
            "timestamp": time.time(),
            "checks": [{"name": r.name, "status": r.status, "duration_ms": r.duration_ms} for r in results],
        }


class PipelineMonitor:
    """Central monitor for pipeline health, metrics, and events.

    Integrates a HealthRegistry and provides methods to record
    time-series metrics and structured events.
    """

    def __init__(self):
        """Initialize the monitor with default health checks."""
        self._metrics: dict[str, list[float]] = {}
        self._events: list[dict[str, Any]] = []
        self.health = HealthRegistry()
        self._setup_default_checks()

    def _setup_default_checks(self) -> None:
        self.health.register("disk_space", self._check_disk)
        self.health.register("memory", self._check_memory)

    def _check_disk(self) -> HealthCheck:
        import os
        try:
            st = os.statvfs(".")
            free_gb = st.f_frsize * st.f_bavail / (1024 ** 3)
            if free_gb < 0.1:
                return HealthCheck(name="disk_space", status="error", message=f"Low disk: {free_gb:.2f} GB free")
            return HealthCheck(name="disk_space", status="ok", message=f"{free_gb:.2f} GB free")
        except Exception:
            return HealthCheck(name="disk_space", status="ok", message="disk check unavailable")

    def _check_memory(self) -> HealthCheck:
        import os
        try:
            if hasattr(os, "getloadavg"):
                load = os.getloadavg()
                return HealthCheck(name="memory", status="ok", message=f"Load: {load[0]:.2f}, {load[1]:.2f}, {load[2]:.2f}")
        except Exception:
            pass
        return HealthCheck(name="memory", status="ok", message="memory check unavailable")

    def record_metric(self, name: str, value: float) -> None:
        """Record a time-stamped metric value.

        Maintains a rolling window of the last 1000 data points per
        metric name.

        Args:
            name: Metric identifier.
            value: Numeric value to record.
        """
        if name not in self._metrics:
            self._metrics[name] = []
        self._metrics[name].append((time.time(), value))
        if len(self._metrics[name]) > 1000:
            self._metrics[name] = self._metrics[name][-1000:]

    def record_event(self, event_type: str, data: Any = None) -> None:
        """Record a structured event.

        Maintains a rolling window of the last 500 events.

        Args:
            event_type: Event category string.
            data: Optional payload associated with the event.
        """
        self._events.append({
            "type": event_type,
            "data": data,
            "timestamp": time.time(),
        })
        if len(self._events) > 500:
            self._events = self._events[-500:]

    def get_metrics(self, name: str, window: float = 300.0) -> list[tuple[float, float]]:
        """Retrieve recent metric data points within a time window.

        Args:
            name: Metric name.
            window: Time window in seconds (default 5 min).

        Returns:
            List of (timestamp, value) tuples.
        """
        now = time.time()
        return [(t, v) for t, v in self._metrics.get(name, []) if now - t < window]

    def get_events(self, event_type: str | None = None, limit: int = 50) -> list[dict[str, Any]]:
        """Retrieve recent events, optionally filtered by type.

        Args:
            event_type: If provided, only return events of this type.
            limit: Maximum number of events to return.

        Returns:
            List of event dicts.
        """
        events = self._events
        if event_type:
            events = [e for e in events if e["type"] == event_type]
        return events[-limit:]

    def report(self) -> dict[str, Any]:
        """Generate a summary report of health, metrics, and events.

        Returns:
            Dict with health summary, metric counts, and recent event info.
        """
        return {
            "health": self.health.summary(),
            "metrics": {k: len(v) for k, v in self._metrics.items()},
            "recent_events": len(self._events[-10:]),
            "timestamp": time.time(),
        }


class MetricsCollector:
    """Convenience wrapper around PipelineMonitor for observing DataTable objects.

    Records row/column/cell counts and null percentages, operation
    durations, and supports context-manager timing.
    """

    def __init__(self, monitor: PipelineMonitor, prefix: str = ""):
        """Initialize the collector.

        Args:
            monitor: The underlying PipelineMonitor instance.
            prefix: Optional prefix for metric names.
        """
        self.monitor = monitor
        self.prefix = prefix

    def observe_table(self, table: DataTable, name: str = "") -> None:
        """Record size and null-percentage metrics for a DataTable.

        Args:
            table: The DataTable to observe.
            name: Optional name to distinguish the table in metric names.
        """
        label = f"{self.prefix}_{name}" if self.prefix else name
        self.monitor.record_metric(f"{label}.nrows", table.nrows)
        self.monitor.record_metric(f"{label}.ncols", len(table.columns))
        total_cells = table.nrows * len(table.columns)
        self.monitor.record_metric(f"{label}.cells", total_cells)
        null_counts = sum(
            sum(1 for v in table.get_column(c) if v is None)
            for c in table.columns
        )
        if total_cells > 0:
            null_pct = null_counts / total_cells * 100
            self.monitor.record_metric(f"{label}.null_pct", null_pct)

    def observe_duration(self, operation: str, duration_ms: float) -> None:
        """Record the duration of an operation.

        Args:
            operation: Operation name.
            duration_ms: Duration in milliseconds.
        """
        label = f"{self.prefix}_{operation}" if self.prefix else operation
        self.monitor.record_metric(f"{label}.duration_ms", duration_ms)

    def track(self, operation: str) -> _Timer:
        """Return a context manager that records the duration of a block.

        Args:
            operation: Operation name for the recorded metric.

        Returns:
            A _Timer context manager.
        """
        return _Timer(self, operation)


class _Timer:
    def __init__(self, collector: MetricsCollector, operation: str):
        self.collector = collector
        self.operation = operation
        self.start: float = 0.0

    def __enter__(self) -> _Timer:
        self.start = time.time()
        return self

    def __exit__(self, *args: Any) -> None:
        duration = (time.time() - self.start) * 1000
        self.collector.observe_duration(self.operation, duration)
