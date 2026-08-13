from __future__ import annotations

"""Tests for pipeline.exceptions module."""

import pytest
from pipeline.exceptions import (
    PipelineError,
    DataError,
    SchemaError,
    ConfigError,
    IngestError,
    TransformError,
    ValidationError,
    ProfilingError,
    ReportError,
    StreamingError,
    FeatureError,
    AnalysisError,
    ExecutionError,
    CacheError,
    PersistenceError,
    JobError,
    MonitoringError,
    APITError,
    raise_for_category,
)


def test_all_exception_types():
    assert issubclass(DataError, PipelineError)
    assert issubclass(SchemaError, PipelineError)
    assert issubclass(ConfigError, PipelineError)
    assert issubclass(IngestError, PipelineError)
    assert issubclass(TransformError, PipelineError)
    assert issubclass(ValidationError, PipelineError)
    assert issubclass(ProfilingError, PipelineError)
    assert issubclass(ReportError, PipelineError)
    assert issubclass(StreamingError, PipelineError)
    assert issubclass(FeatureError, PipelineError)
    assert issubclass(AnalysisError, PipelineError)
    assert issubclass(ExecutionError, PipelineError)
    assert issubclass(CacheError, PipelineError)
    assert issubclass(PersistenceError, PipelineError)
    assert issubclass(JobError, PipelineError)
    assert issubclass(MonitoringError, PipelineError)
    assert issubclass(APITError, PipelineError)


def test_exception_message():
    err = DataError("test message")
    assert str(err) == "test message"


def test_raise_for_category_data():
    with pytest.raises(DataError):
        raise_for_category("data", "bad data")


def test_raise_for_category_config():
    with pytest.raises(ConfigError):
        raise_for_category("config", "bad config")


def test_raise_for_category_ingest():
    with pytest.raises(IngestError):
        raise_for_category("ingest", "bad ingest")


def test_raise_for_category_validate():
    with pytest.raises(ValidationError):
        raise_for_category("validate", "bad validate")


def test_raise_for_category_analysis():
    with pytest.raises(AnalysisError):
        raise_for_category("analysis", "bad analysis")


def test_raise_for_category_unknown():
    with pytest.raises(PipelineError):
        raise_for_category("unknown", "default error")


def test_raise_for_category_api():
    with pytest.raises(APITError):
        raise_for_category("api", "api error")


def test_raise_for_category_execution():
    with pytest.raises(ExecutionError):
        raise_for_category("execution", "execution error")


def test_raise_for_category_persist():
    with pytest.raises(PersistenceError):
        raise_for_category("persist", "persist error")
