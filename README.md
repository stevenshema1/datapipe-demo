# DataPipe

A modular data processing pipeline for CSV/JSON ingestion, cleaning, transformation, validation, and analytics reporting.

## Features

- **Ingestion**: Read CSV (with encoding detection) and JSON (records/columns orientation)
- **Cleaning**: Null handling, deduplication, outlier detection (IQR/Z-score), type coercion, whitespace stripping
- **Transformation**: Min-max/z-score normalization, binning, one-hot/label encoding, nested JSON flattening
- **Analytics**: Group-by aggregation (sum, mean, median, min, max, count, std), pivot tables, summary statistics
- **Validation**: Schema validation, drift detection, constraint checking (not-null, unique, range)
- **Profiling**: Skewness, kurtosis, frequency tables, quantiles, full dataset profiling
- **Reporting**: Console, HTML, CSV, ASCII/HTML bar charts, PDF (via weasyprint or reportlab)
- **CLI**: Configurable pipeline with --drop-nulls, --group-by, --agg, --pivot, --summary, --profile, and more

## Quick Start

```bash
pip install -e .

# Ingest and view
datapipe sample_data/sales.csv

# Clean and summarize
datapipe sample_data/messy_data.csv --drop-nulls --summary

# Group and aggregate
datapipe sample_data/sales.csv --group-by region --agg sum_units sum_price

# Full pipeline with config
datapipe sample_data/sales.csv --drop-nulls --group-by category --agg sum_units mean_price --output report.html --format html --report-title "Sales Report"
```

## Project Structure

```
pipeline/
├── core/           DataTable, type inference/coercion, Schema
├── ingest/         CSV and JSON readers
├── clean/          Null handling, dedup, outliers, type coercion
├── analytics/      Group-by, aggregation, pivot, summary
├── transform/      Normalization, binning, encoding, JSON flattening
├── validate/       Schema validation, drift detection, constraints
├── profiling/      Skewness, kurtosis, frequency, quantiles
├── report/         HTML, console, CSV, charts, PDF
├── config/         Pipeline config loading and execution
├── utils/          Encoding detection
├── cli.py          Command-line interface
└── logging_setup.py  Logging configuration
```

## Testing

```bash
pip install pytest
pytest tests/ -v
```
