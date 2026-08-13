from __future__ import annotations

"""Handler functions for all datapipe CLI subcommands.

Each ``cmd_*`` function receives the parsed ``argparse.Namespace``
and orchestrates the relevant pipeline operations (ingestion,
cleaning, transformation, validation, reporting, etc.).
"""

import argparse
import sys

from pipeline.analytics.aggregations import aggregate, pivot_table, summarize
from pipeline.clean.cleaners import (
    coerce_types,
    drop_duplicates,
    drop_nulls,
    fill_nulls,
    remove_outliers,
    strip_whitespace,
)
from pipeline.config.pipeline_config import PipelineConfig, run_pipeline_from_config
from pipeline.core.types import DataType
from pipeline.ingest.csv_reader import read_csv
from pipeline.ingest.json_reader import read_json
from pipeline.profiling.stats import profile_dataset
from pipeline.report.console_renderer import render_console
from pipeline.report.csv_writer import write_csv
from pipeline.report.html_renderer import save_html
from pipeline.sampler.data_sampler import sample_rows, stratified_sample
from pipeline.transform.binning import bin_column, quantile_bin
from pipeline.transform.encoding import label_encode, one_hot_encode
from pipeline.transform.flatten import flatten_json_column
from pipeline.transform.normalize import normalize_minmax, normalize_zscore
from pipeline.validate.constraints import NotNullConstraint, RangeConstraint, UniqueConstraint, check_constraints
from pipeline.utils.encoding import detect_encoding


def _load_input(args: argparse.Namespace) -> tuple:
    """Detect input type, load the file, and return a (DataTable, type) tuple.

    Args:
        args: Parsed CLI arguments (must include ``input`` and optionally ``type``,
              ``encoding``, ``delimiter``, ``no_header``, ``skip_rows``, ``orient``).

    Returns:
        Tuple of (DataTable, str) where str is ``"csv"`` or ``"json"``.

    Raises:
        SystemExit: If the input type cannot be detected.
    """
    input_type = getattr(args, "type", None) or (
        "csv" if args.input.endswith(".csv") else "json" if args.input.endswith(".json") else None
    )
    if not input_type:
        print("Could not detect input type. Use --type csv or --type json.", file=sys.stderr)
        sys.exit(1)

    encoding = getattr(args, "encoding", None) or detect_encoding(args.input)

    if input_type == "csv":
        table = read_csv(
            args.input,
            delimiter=getattr(args, "delimiter", ","),
            has_header=not getattr(args, "no_header", False),
            encoding=encoding,
            skip_rows=getattr(args, "skip_rows", 0),
        )
    else:
        table = read_json(args.input, orient=getattr(args, "orient", "records"))

    return table, input_type


def cmd_run(args: argparse.Namespace) -> None:
    """Run the full pipeline: ingest, clean, transform, aggregate, and output.

    Args:
        args: Parsed CLI arguments with optional cleaning/transformation flags,
              group-by/aggregation, pivot, profiling, summary, and output settings.
    """
    table, _ = _load_input(args)

    if args.coerce:
        type_map = {}
        for entry in args.coerce.split(","):
            col, t = entry.split(":", 1)
            type_map[col.strip()] = DataType(t.strip().lower())
        table = coerce_types(table, type_map)

    if args.strip is not None:
        table = strip_whitespace(table, columns=args.strip if args.strip else None)

    if args.drop_nulls is not None:
        table = drop_nulls(table, columns=args.drop_nulls if args.drop_nulls else None)

    if args.fill_nulls or args.fill_strategy:
        table = fill_nulls(table, value=args.fill_nulls, strategy=args.fill_strategy)

    if args.dedup is not None:
        table = drop_duplicates(table, columns=args.dedup if args.dedup else None)

    if args.outliers:
        col, method = args.outliers
        table = remove_outliers(table, col, method=method, factor=args.outlier_factor)

    if args.group_by and args.agg:
        aggs = {}
        for a in args.agg:
            parts = a.split("_", 1)
            if len(parts) == 2:
                aggs[a] = parts[0]
        table = aggregate(table, keys=args.group_by, aggregations=aggs)

    if args.pivot:
        index, columns, values, aggfunc = args.pivot
        table = pivot_table(table, index, columns, values, aggfunc)

    if args.profile:
        profile = profile_dataset(table)
        print(render_console(profile))
        print()

    if args.summary:
        summary = summarize(table)
        print(render_console(summary))
        print()

    if args.output:
        if args.format == "html":
            save_html(table, args.output, title=args.report_title)
        elif args.format == "csv":
            write_csv(table, args.output)
        else:
            with open(args.output, "w", encoding="utf-8") as f:
                f.write(render_console(table))
    else:
        print(render_console(table))


def cmd_profile(args: argparse.Namespace) -> None:
    """Profile a dataset and print statistics.

    Args:
        args: Parsed CLI arguments (``input``, ``type``, ``encoding``).
    """
    table, _ = _load_input(args)
    profile = profile_dataset(table)
    print(render_console(profile))


def cmd_validate(args: argparse.Namespace) -> None:
    """Validate data against not-null, unique, and range constraints.

    Args:
        args: Parsed CLI arguments (``not_null``, ``unique``, ``range``).
    """
    table, _ = _load_input(args)
    constraints = []
    if args.not_null:
        for col in args.not_null:
            constraints.append(NotNullConstraint(col))
    if args.unique:
        for col in args.unique:
            constraints.append(UniqueConstraint(col))
    if args.range:
        for col, min_s, max_s in args.range:
            constraints.append(RangeConstraint(col, min_val=float(min_s), max_val=float(max_s)))
    results = check_constraints(table, constraints)
    if results:
        print("Constraint violations found:")
        for col, violations in results.items():
            print(f"  {col}:")
            for v in violations:
                print(f"    - {v}")
    else:
        print("All constraints passed.")


def cmd_sample(args: argparse.Namespace) -> None:
    """Sample rows from a dataset, optionally stratified.

    Args:
        args: Parsed CLI arguments (``input``, ``n``, ``stratified``, ``seed``, ``output``).
    """
    table, _ = _load_input(args)
    if args.stratified:
        result = stratified_sample(table, args.stratified, n=args.n, seed=args.seed)
    else:
        result = sample_rows(table, n=args.n, seed=args.seed)
    if args.output:
        write_csv(result, args.output)
    else:
        print(render_console(result))


def cmd_transform(args: argparse.Namespace) -> None:
    """Apply transformations: normalize, bin, encode, flatten.

    Args:
        args: Parsed CLI arguments with transformation flags
              (``normalize``, ``zscore``, ``bin``, ``quantile``,
               ``one_hot``, ``label``, ``flatten``, ``output``).
    """
    table, _ = _load_input(args)
    if args.normalize:
        table = normalize_minmax(table, columns=args.normalize)
    if args.zscore:
        table = normalize_zscore(table, columns=args.zscore)
    if args.bin:
        col, bins = args.bin
        table = bin_column(table, col, bins=int(bins))
    if args.quantile:
        col, q = args.quantile
        table = quantile_bin(table, col, q=int(q))
    if args.one_hot:
        for col in args.one_hot:
            table = one_hot_encode(table, col)
    if args.label:
        for col in args.label:
            table = label_encode(table, col)
    if args.flatten:
        for col in args.flatten:
            table = flatten_json_column(table, col)
    if args.output:
        write_csv(table, args.output)
    else:
        print(render_console(table))


def cmd_config(args: argparse.Namespace) -> None:
    """Run a full pipeline from a JSON config file.

    Args:
        args: Parsed CLI arguments (``config_file``).
    """
    from pipeline.config.pipeline_config import PipelineConfig
    config = PipelineConfig.load(args.config_file)
    table = run_pipeline_from_config(config)
    print(render_console(table))


def cmd_describe(args: argparse.Namespace) -> None:
    """Print detailed statistics (including min, max, mean, median, null counts).

    Args:
        args: Parsed CLI arguments (``input``, ``type``).
    """
    table, _ = _load_input(args)
    print()
    print(table.info())
    print()
    dtypes = table.get_dtypes()
    for col, dtype in dtypes.items():
        vals = table.get_column(col)
        numeric = [v for v in vals if isinstance(v, (int, float))]
        nulls = vals.count(None)
        print(f"  {col:<20} type={dtype:<8} nulls={nulls:<4} non-null={len(vals) - nulls}")
        if numeric:
            import statistics
            print(f"  {'':<20} min={min(numeric):<12} max={max(numeric):<12} mean={statistics.mean(numeric):<12.2f} median={statistics.median(numeric):<12.2f}")
    print(f"\n  Memory: {table.memory_usage(deep=True)} bytes")


def cmd_schema(args: argparse.Namespace) -> None:
    """Show the schema (column names, types, nullability) of a dataset.

    Args:
        args: Parsed CLI arguments (``input``, ``type``, ``json``).
    """
    table, _ = _load_input(args)
    if getattr(args, "json", False):
        schema = {"columns": []}
        for col in table.schema.columns:
            schema["columns"].append({"name": col.name, "type": col.dtype.value, "nullable": col.nullable})
        import json
        print(json.dumps(schema, indent=2))
    else:
        print(f"Schema for {len(table.columns)} columns / {table.nrows} rows:")
        for col in table.schema.columns:
            print(f"  {col.name:<20} {col.dtype.value:<10} nullable={col.nullable}")
        print()


def cmd_audit(args: argparse.Namespace) -> None:
    """Display audit trail entries, optionally filtered by action.

    Args:
        args: Parsed CLI arguments (``limit``, ``action``).
    """
    audit = get_audit()
    entries = audit.filter(action=args.action) if args.action else audit.entries(limit=args.limit)
    if not entries:
        print("No audit entries found.")
        return
    print(f"Audit Trail ({len(entries)} entries):")
    for e in entries:
        import datetime
        ts = datetime.datetime.fromtimestamp(e.timestamp).strftime("%Y-%m-%d %H:%M:%S")
        print(f"  [{ts}] {e.action:20s} {e.table_name or '-'}")
        if e.details:
            for k, v in e.details.items():
                print(f"    {k}: {v}")


def cmd_rules(args: argparse.Namespace) -> None:
    """Validate data against a JSON rules config and print results.

    Args:
        args: Parsed CLI arguments (``input``, ``config``, ``type``).
    """
    table, _ = _load_input(args)
    import json
    with open(args.config, "r", encoding="utf-8") as f:
        config = json.load(f)
    from pipeline.rules import validate_from_config
    report = validate_from_config(table, config)
    print(f"Validation results: {report.total} rules, {report.failures} failures")
    for r in report.rules:
        status = "PASS" if r.passed else "FAIL"
        print(f"  [{status}] {r.rule}")
        for err in r.errors:
            print(f"    - {err.get('error', '')} (row={err.get('row', '-')}, col={err.get('column', '-')})")


def cmd_batch(args: argparse.Namespace) -> None:
    """Process multiple files (batch or merge with a join strategy).

    Args:
        args: Parsed CLI arguments (``files``, ``output``, ``merge``).
    """

    def cb(name, dt, idx, total):
        print(f"  [{idx}/{total}] {name}: {dt.nrows} rows, {len(dt.columns)} cols")

    if args.merge != "none":
        print(f"Merging {len(args.files)} files with '{args.merge}' strategy:")
        result = merge_files(args.files, how=args.merge, callback=cb)
        print(f"\nResult: {result.nrows} rows, {len(result.columns)} columns")
        if args.output:
            from pipeline.report.csv_writer import write_csv
            write_csv(result, args.output)
            print(f"Saved to {args.output}")
        else:
            print(render_console(result))
    else:
        print(f"Processing {len(args.files)} files:")
        results = batch_process(args.files, callback=cb)
        for name, dt in results.items():
            print(f"  {name}: {dt.nrows} rows, {len(dt.columns)} cols")


def cmd_report(args: argparse.Namespace) -> None:
    """Generate an advanced HTML report from a dataset.

    Args:
        args: Parsed CLI arguments (``input``, ``output``, ``title``, ``type``).
    """
    table, _ = _load_input(args)
    from pipeline.report.advanced_report import generate_advanced_report
    html = generate_advanced_report(table, title=args.title)
    with open(args.output, "w", encoding="utf-8") as f:
        f.write(html)
    print(f"Report saved to {args.output}")
