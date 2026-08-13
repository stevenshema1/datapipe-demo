from pipeline.utils.progress import (
    LoggingProgress,
    NullProgress,
    ProgressEvent,
    ProgressManager,
    ProgressReport,
)


def test_null_progress():
    cb = NullProgress()
    report = ProgressReport(event=ProgressEvent.STARTED, step="test", message="hello")
    cb(report)


def test_logging_progress(capsys):
    cb = LoggingProgress()
    report = ProgressReport(event=ProgressEvent.COMPLETED, step="load", current=10, total=10, message="done")
    cb(report)
    captured = capsys.readouterr()
    assert "completed" in captured.out
    assert "load" in captured.out


def test_progress_manager():
    reports = []
    mgr = ProgressManager(callback=lambda r: reports.append(r))
    mgr.report(ProgressEvent.STARTED, step="ingest", message="begin")
    assert len(reports) == 1
    assert reports[0].event == ProgressEvent.STARTED
    assert reports[0].step == "ingest"


def test_progress_manager_multiple():
    reports = []
    mgr = ProgressManager(callback=lambda r: reports.append(r))
    mgr.report(ProgressEvent.READING, step="csv", current=0, total=100)
    mgr.report(ProgressEvent.COMPLETED, step="csv", current=100, total=100)
    assert len(reports) == 2
    assert reports[1].event == ProgressEvent.COMPLETED


def test_progress_manager_elapsed():
    reports = []
    mgr = ProgressManager(callback=lambda r: reports.append(r))
    mgr.report(ProgressEvent.STARTED, step="test")
    assert reports[0].elapsed >= 0.0
