from __future__ import annotations

import json
import typing
from typing import Any


class PipelineError(Exception):
    """Base exception for all pipeline errors."""


class DataError(PipelineError):
    """Raised when data is malformed, missing, or cannot be processed."""


class SchemaError(PipelineError):
    """Raised when a schema mismatch or validation failure occurs."""


class ConfigError(PipelineError):
    """Raised when pipeline configuration is invalid or incomplete."""


class IngestError(PipelineError):
    """Raised when data ingestion (CSV, JSON, XML) fails."""


class TransformError(PipelineError):
    """Raised when a data transformation step cannot be applied."""


class ValidationError(PipelineError):
    """Raised when data fails constraint or rule validation."""


class ProfilingError(PipelineError):
    """Raised when statistical profiling of a dataset fails."""


class ReportError(PipelineError):
    """Raised when report generation (HTML, PDF, CSV) fails."""


class StreamingError(PipelineError):
    """Raised when streaming data processing encounters an issue."""


class FeatureError(PipelineError):
    """Raised when feature engineering fails."""


class AnalysisError(PipelineError):
    """Raised when analytics computations (group by, pivot, agg) fail."""


class ExecutionError(PipelineError):
    """Raised when DAG pipeline execution encounters a runtime failure."""


class CacheError(PipelineError):
    """Raised when caching operations (read/write/invalidate) fail."""


class PersistenceError(PipelineError):
    """Raised when persistence operations (save/load/delete) fail."""


class JobError(PipelineError):
    """Raised when a background job fails to execute or complete."""


class MonitoringError(PipelineError):
    """Raised when monitoring or metrics recording fails."""


class APITError(PipelineError):
    """Raised when the REST API encounters an error."""


_ERROR_MAP: dict[str, type[PipelineError]] = {
    "data": DataError,
    "schema": SchemaError,
    "config": ConfigError,
    "ingest": IngestError,
    "transform": TransformError,
    "validate": ValidationError,
    "profiling": ProfilingError,
    "report": ReportError,
    "streaming": StreamingError,
    "feature": FeatureError,
    "analysis": AnalysisError,
    "execution": ExecutionError,
    "cache": CacheError,
    "persist": PersistenceError,
    "job": JobError,
    "monitor": MonitoringError,
    "api": APITError,
}


def raise_for_category(category: str, message: str) -> typing.NoReturn:
    """Raise the appropriate PipelineError subclass based on a category string.

    Args:
        category: Short category key (e.g. 'data', 'config', 'ingest').
        message: Human-readable error description.

    Raises:
        The corresponding PipelineError subclass, or PipelineError if unknown.
    """
    exc_cls = _ERROR_MAP.get(category, PipelineError)
    raise exc_cls(message)
