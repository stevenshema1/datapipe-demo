"""Pipeline configuration and execution from a JSON config file.

Defines the :class:`PipelineConfig` dataclass that captures all
user-configurable pipeline options, together with :func:`load_config`
to deserialize a JSON file and :func:`run_pipeline_from_config` to
execute the full pipeline based on that configuration.
"""

from __future__ import annotations

import json
from dataclasses import dataclass, field
from typing import Any

from pipeline.analytics.aggregations import aggregate, pivot_table, summarize
from pipeline.clean.cleaners import (
    coerce_types,
    drop_duplicates,
    drop_nulls,
    fill_nulls,
    remove_outliers,
    strip_whitespace,
)
from pipeline.core.datatable import DataTable
from pipeline.core.types import DataType
from pipeline.ingest.csv_reader import read_csv
from pipeline.ingest.json_reader import read_json
from pipeline.profiling.stats import profile_dataset
from pipeline.report.csv_writer import write_csv
from pipeline.report.html_renderer import save_html
from pipeline.utils.encoding import detect_encoding


@dataclass
class PipelineConfig:
    """Configuration dataclass for a full pipeline run.

    Attributes:
        input: Path to the input data file.
        input_type: ``"csv"`` or ``"json"`` (auto-detected from extension if empty).
        delimiter: CSV delimiter (default ``","``).
        has_header: Whether the CSV has a header row (default True).
        encoding: File encoding (auto-detected if empty).
        orient: JSON orientation string (default ``"records"``).
        skip_rows: Number of rows to skip at the start of a CSV file.
        drop_nulls: Columns for which null rows should be dropped.
        fill_nulls_value: Static value for null filling.
        fill_nulls_strategy: Strategy name (e.g. ``"mean"``, ``"ffill"``).
        dedup: Columns to consider for duplicate detection.
        strip: Columns to strip whitespace from.
        outliers: Two-element list ``[column, method]`` for outlier removal.
        outlier_factor: IQR multiplier for outlier detection (default 1.5).
        coerce: Mapping of column names to target type names.
        group_by: Columns to group by for aggregation.
        agg: Aggregation specification dict.
        pivot: Four-element list ``[index, columns, values, aggfunc]``.
        output: Path for the output file.
        output_format: ``"console"``, ``"csv"``, or ``"html"``.
        report_title: Title for HTML reports.
        show_summary: Whether to compute and display a summary.
        profile: Whether to run dataset profiling.
    """

    input: str = ""
    input_type: str = ""
    delimiter: str = ","
    has_header: bool = True
    encoding: str = "utf-8"
    orient: str = "records"
    skip_rows: int = 0

    drop_nulls: list[str] | None = None
    fill_nulls_value: Any = None
    fill_nulls_strategy: str = ""
    dedup: list[str] | None = None
    strip: list[str] | None = None
    outliers: list[str] | None = None
    outlier_factor: float = 1.5
    coerce: dict[str, str] = field(default_factory=dict)

    group_by: list[str] | None = None
    agg: dict[str, str] = field(default_factory=dict)
    pivot: list[str] | None = None

    output: str = ""
    output_format: str = "console"
    report_title: str = "Data Report"
    show_summary: bool = False
    profile: bool = False

    @classmethod
    def load(cls, filepath: str) -> PipelineConfig:
        """Load configuration from a JSON file.

        Args:
            filepath: Path to the JSON config file.

        Returns:
            A populated ``PipelineConfig`` instance.
        """
        return load_config(filepath)


def load_config(filepath: str) -> PipelineConfig:
    """Load and populate a PipelineConfig from a JSON file.

    Auto-detects *encoding* via :func:`~pipeline.utils.encoding.detect_encoding`
    and *input_type* from the file extension when not specified.

    Args:
        filepath: Path to the JSON configuration file.

    Returns:
        A fully resolved ``PipelineConfig`` instance.
    """
    with open(filepath, "r", encoding="utf-8") as f:
        raw = json.load(f)

    config = PipelineConfig(**{k: v for k, v in raw.items() if k in PipelineConfig.__dataclass_fields__})

    if not config.encoding:
        config.encoding = detect_encoding(config.input)

    if not config.input_type:
        if config.input.endswith(".csv"):
            config.input_type = "csv"
        elif config.input.endswith(".json"):
            config.input_type = "json"

    return config


def run_pipeline_from_config(config: PipelineConfig) -> DataTable:
    """Execute the full pipeline as defined by a PipelineConfig.

    Performs, in order: ingestion, type coercion, whitespace stripping,
    null dropping/filling, deduplication, outlier removal, aggregation,
    pivoting, optional summary/profiling, and output writing.

    Args:
        config: A fully resolved ``PipelineConfig`` instance.

    Returns:
        The processed ``DataTable`` resulting from the pipeline run.
    """
    if config.input_type == "csv":
        table = read_csv(
            config.input,
            delimiter=config.delimiter,
            has_header=config.has_header,
            encoding=config.encoding,
            skip_rows=config.skip_rows,
        )
    else:
        table = read_json(config.input, orient=config.orient)

    if config.coerce:
        type_map = {k: DataType(v.lower()) for k, v in config.coerce.items()}
        table = coerce_types(table, type_map)

    if config.strip is not None:
        table = strip_whitespace(table, columns=config.strip if config.strip else None)

    if config.drop_nulls is not None:
        table = drop_nulls(table, columns=config.drop_nulls if config.drop_nulls else None)

    if config.fill_nulls_value or config.fill_nulls_strategy:
        table = fill_nulls(table, value=config.fill_nulls_value, strategy=config.fill_nulls_strategy)

    if config.dedup is not None:
        table = drop_duplicates(table, columns=config.dedup if config.dedup else None)

    if config.outliers:
        table = remove_outliers(table, config.outliers[0], method=config.outliers[1], factor=config.outlier_factor)

    if config.group_by and config.agg:
        table = aggregate(table, keys=config.group_by, aggregations=config.agg)

    if config.pivot:
        table = pivot_table(table, config.pivot[0], config.pivot[1], config.pivot[2], config.pivot[3])

    if config.show_summary:
        summary = summarize(table)

    if config.profile:
        profile = profile_dataset(table)

    if config.output:
        if config.output_format == "html":
            save_html(table, config.output, title=config.report_title)
        elif config.output_format == "csv":
            write_csv(table, config.output)

    return table
