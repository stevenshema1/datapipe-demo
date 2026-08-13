from __future__ import annotations

"""datapipe — A production-grade data processing pipeline.

This package provides a modular pipeline for CSV/JSON/XML data
ingestion, cleaning, transformation, analytics, validation, and
reporting. It is distributed as a self-contained package with zero
external Python dependencies (stdlib-only).

Key subpackages and modules:

- ``pipeline.core`` — DataTable (columnar data store), types, Schema
- ``pipeline.ingest`` — CSV, JSON, XML readers with edge-case handling
- ``pipeline.clean`` — null handling, deduplication, outlier removal
- ``pipeline.transform`` — binning, normalization, encoding, flattening
- ``pipeline.analytics`` — group-by, pivot, aggregations, SMA, EMA,
  regression, k-means, statistical tests (chi-square, ANOVA)
- ``pipeline.validate`` — constraint checking, schema validation,
  cross-validation (k-fold, train/test split, stratified)
- ``pipeline.report`` — HTML, PDF, CSV, console, SVG chart, notebook
- ``pipeline.sql`` — SQL queries via in-memory sqlite3
- ``pipeline.orchestrate`` — DAG-based multi-step pipeline execution
- ``pipeline.streaming`` — row-by-row streaming for large files
- ``pipeline.expr`` — Operator-precedence expression evaluator
- ``pipeline.sampler`` — Random, stratified, and reproducible sampling
- ``pipeline.profiling`` — Dataset profiling (skewness, kurtosis, quantiles)
- ``pipeline.features`` — Polynomial, interaction, date, text features
- ``pipeline.timeseries`` — Rolling windows, lags, diffs, resampling
- ``pipeline.stats`` — Pearson/Spearman correlation, covariance, t-test
- ``pipeline.jobs`` — Background job queue with threaded workers
- ``pipeline.persistence`` — SQLite-backed data/run/export store
- ``pipeline.monitoring`` — Health registry, metrics collector
- ``pipeline.rules`` — Configurable validation rule engine
- ``pipeline.audit`` — Global audit trail with filtering and export
- ``pipeline.multi`` — Batch file processing and merge
- ``pipeline.api`` — REST API with interactive dashboard
- ``pipeline.cli`` — Command-line interface with 15 subcommands
- ``pipeline.config`` — Pipeline configuration with JSON Schema
- ``pipeline.exceptions`` — Exception hierarchy (19 types)
- ``pipeline.utils`` — Caching, encoding detection, progress bars,
  data generators, edge-case helpers, type inference
- ``pipeline.logging_setup`` — Rotating-file logging with per-module levels
"""

from pipeline.core.datatable import DataTable
from pipeline.core.types import DataType, Schema, Column

__all__ = [
    "DataTable",
    "DataType",
    "Schema",
    "Column",
]
