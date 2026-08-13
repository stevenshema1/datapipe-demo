from __future__ import annotations

"""Command-line interface for the data processing pipeline.

Defines the argument parser and dispatches commands to
the corresponding handler functions in cli_commands.
"""

import argparse
import sys

from pipeline import cli_commands

__all__ = ["main"]


def main() -> None:
    """Entry point for the datapipe CLI.

    Builds the argument parser with subcommands for run, profile,
    validate, sample, transform, config, describe, schema, audit,
    rules, batch, and report, then dispatches to the appropriate
    handler.
    """
    parser = argparse.ArgumentParser(
        prog="datapipe",
        description="Data processing pipeline - ingest, clean, transform, analyze, and report",
    )
    parser.add_argument("--version", action="version", version="datapipe 0.1.0")

    sub = parser.add_subparsers(dest="command", help="Available commands")

    run_p = sub.add_parser("run", help="Run the full pipeline on an input file")
    run_p.add_argument("input", help="Input file (CSV or JSON)")
    run_p.add_argument("--type", choices=["csv", "json"], help="Input type")
    run_p.add_argument("--delimiter", default=",", help="CSV delimiter")
    run_p.add_argument("--no-header", action="store_true", help="CSV has no header row")
    run_p.add_argument("--skip-rows", type=int, default=0)
    run_p.add_argument("--encoding", help="File encoding")
    run_p.add_argument("--orient", default="records", choices=["records", "columns"], help="JSON orientation")
    run_p.add_argument("--drop-nulls", nargs="*")
    run_p.add_argument("--fill-nulls")
    run_p.add_argument("--fill-strategy", choices=["mean", "median", "mode", "ffill", "bfill"])
    run_p.add_argument("--dedup", nargs="*")
    run_p.add_argument("--strip", nargs="*")
    run_p.add_argument("--outliers", nargs=2, metavar=("COLUMN", "METHOD"))
    run_p.add_argument("--outlier-factor", type=float, default=1.5)
    run_p.add_argument("--coerce")
    run_p.add_argument("--group-by", nargs="+")
    run_p.add_argument("--agg", nargs="+")
    run_p.add_argument("--pivot", nargs=4, metavar=("INDEX", "COLUMNS", "VALUES", "AGGFUNC"))
    run_p.add_argument("--output")
    run_p.add_argument("--format", choices=["csv", "html", "console"], default="console")
    run_p.add_argument("--report-title", default="Data Report")
    run_p.add_argument("--summary", action="store_true")
    run_p.add_argument("--profile", action="store_true")

    profile_p = sub.add_parser("profile", help="Profile a dataset")
    profile_p.add_argument("input")
    profile_p.add_argument("--type", choices=["csv", "json"])
    profile_p.add_argument("--encoding")

    validate_p = sub.add_parser("validate", help="Validate data against constraints")
    validate_p.add_argument("input")
    validate_p.add_argument("--not-null", nargs="+", help="Columns that must not be null")
    validate_p.add_argument("--unique", nargs="+", help="Columns that must be unique")
    validate_p.add_argument("--range", nargs=3, metavar=("COLUMN", "MIN", "MAX"), action="append")

    sample_p = sub.add_parser("sample", help="Sample rows from a dataset")
    sample_p.add_argument("input")
    sample_p.add_argument("--n", type=int, default=10)
    sample_p.add_argument("--stratified", help="Column to stratify on")
    sample_p.add_argument("--seed", type=int)
    sample_p.add_argument("--output")

    transform_p = sub.add_parser("transform", help="Apply transformations")
    transform_p.add_argument("input")
    transform_p.add_argument("--normalize", nargs="+", help="Columns to min-max normalize")
    transform_p.add_argument("--zscore", nargs="+", help="Columns to z-score normalize")
    transform_p.add_argument("--bin", nargs=2, metavar=("COLUMN", "BINS"))
    transform_p.add_argument("--quantile", nargs=2, metavar=("COLUMN", "Q"))
    transform_p.add_argument("--one-hot", nargs="+", help="Columns to one-hot encode")
    transform_p.add_argument("--label", nargs="+", help="Columns to label encode")
    transform_p.add_argument("--flatten", nargs="+", help="Columns to flatten (nested JSON)")
    transform_p.add_argument("--output")

    config_p = sub.add_parser("config", help="Run pipeline from a JSON config file")
    config_p.add_argument("config_file", help="Path to JSON config file")

    describe_p = sub.add_parser("describe", help="Describe a dataset with full statistics")
    describe_p.add_argument("input")
    describe_p.add_argument("--type", choices=["csv", "json"])

    schema_p = sub.add_parser("schema", help="Show schema of a dataset")
    schema_p.add_argument("input")
    schema_p.add_argument("--type", choices=["csv", "json"])
    schema_p.add_argument("--json", action="store_true", help="Output as JSON")

    audit_p = sub.add_parser("audit", help="Show audit trail entries")
    audit_p.add_argument("--limit", type=int, default=20)
    audit_p.add_argument("--action")

    rules_p = sub.add_parser("rules", help="Validate data against rules config")
    rules_p.add_argument("input")
    rules_p.add_argument("config", help="JSON config file with validation rules")
    rules_p.add_argument("--type", choices=["csv", "json"])

    batch_p = sub.add_parser("batch", help="Process multiple files")
    batch_p.add_argument("files", nargs="+", help="Input files")
    batch_p.add_argument("--output")
    batch_p.add_argument("--merge", choices=["concat", "inner", "left"], default="concat")

    report_p = sub.add_parser("report", help="Generate an advanced HTML report")
    report_p.add_argument("input")
    report_p.add_argument("--output", default="report.html")
    report_p.add_argument("--title", default="Data Report")
    report_p.add_argument("--type", choices=["csv", "json"])

    args = parser.parse_args()

    if args.command == "run":
        cli_commands.cmd_run(args)
    elif args.command == "profile":
        cli_commands.cmd_profile(args)
    elif args.command == "validate":
        cli_commands.cmd_validate(args)
    elif args.command == "sample":
        cli_commands.cmd_sample(args)
    elif args.command == "transform":
        cli_commands.cmd_transform(args)
    elif args.command == "config":
        cli_commands.cmd_config(args)
    elif args.command == "describe":
        cli_commands.cmd_describe(args)
    elif args.command == "schema":
        cli_commands.cmd_schema(args)
    elif args.command == "audit":
        cli_commands.cmd_audit(args)
    elif args.command == "rules":
        cli_commands.cmd_rules(args)
    elif args.command == "batch":
        cli_commands.cmd_batch(args)
    elif args.command == "report":
        cli_commands.cmd_report(args)
    else:
        parser.print_help()
        sys.exit(1)


if __name__ == "__main__":
    main()
