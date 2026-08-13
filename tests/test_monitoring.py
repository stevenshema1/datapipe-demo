from pipeline.monitoring import HealthRegistry, PipelineMonitor, MetricsCollector
from pipeline.core.datatable import DataTable


def test_health_registry():
    hr = HealthRegistry()
    hr.register("ok", lambda: type("HC", (), {"name": "ok", "status": "ok", "message": "fine", "duration_ms": 1.0})())
    result = hr.run_check("ok")
    assert result.status == "ok"


def test_health_registry_error():
    hr = HealthRegistry()
    hr.register("bad", lambda: (_ for _ in ()).throw(RuntimeError("fail")))
    result = hr.run_check("bad")
    assert result.status == "error"


def test_health_summary():
    hr = HealthRegistry()
    hr.register("a", lambda: type("HC", (), {"name": "a", "status": "ok", "message": "", "duration_ms": 1.0})())
    summary = hr.summary()
    assert summary["total"] >= 1
    assert summary["ok"] >= 1


def test_monitor_metrics():
    m = PipelineMonitor()
    m.record_metric("cpu", 0.5)
    m.record_metric("cpu", 0.6)
    m.record_metric("mem", 1024)
    assert len(m.get_metrics("cpu")) == 2


def test_monitor_events():
    m = PipelineMonitor()
    m.record_event("pipeline_start", {"input": "test.csv"})
    m.record_event("pipeline_end", {"rows": 100})
    events = m.get_events()
    assert len(events) == 2
    filtered = m.get_events("pipeline_start")
    assert len(filtered) == 1


def test_monitor_report():
    m = PipelineMonitor()
    r = m.report()
    assert "health" in r
    assert "metrics" in r


def test_metrics_collector():
    m = PipelineMonitor()
    c = MetricsCollector(m, prefix="test")
    dt = DataTable.from_columns({"x": [1, 2, 3], "y": [4, None, 6]})
    c.observe_table(dt, "mytable")
    metrics = m.get_metrics("test_mytable.nrows")
    assert len(metrics) == 1
    assert metrics[0][1] == 3


def test_metrics_collector_duration():
    m = PipelineMonitor()
    c = MetricsCollector(m, prefix="test")
    c.observe_duration("load", 150.0)
    metrics = m.get_metrics("test_load.duration_ms")
    assert len(metrics) == 1
