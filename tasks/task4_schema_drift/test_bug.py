"""Task 4: Schema Drift Silently Corrupts Data"""
import io
import warnings

from pipeline.ingest.csv_reader import read_csv


def test_extra_column_triggers_warning():
    csv_content = "Name,Age\nAlice,30,Extra\nBob,25\n"
    buf = io.StringIO(csv_content)
    with warnings.catch_warnings(record=True) as w:
        warnings.simplefilter("always")
        read_csv(buf)
    schema_warnings = [x for x in w if "column" in str(x.message).lower()]
    assert len(schema_warnings) > 0, (
        "Expected a warning when a row has more columns than the header"
    )


def test_missing_column_triggers_warning():
    csv_content = "Name,Age\nAlice\nBob,25\n"
    buf = io.StringIO(csv_content)
    with warnings.catch_warnings(record=True) as w:
        warnings.simplefilter("always")
        read_csv(buf)
    schema_warnings = [x for x in w if "column" in str(x.message).lower()]
    assert len(schema_warnings) > 0, (
        "Expected a warning when a row has fewer columns than the header"
    )


def test_normal_csv_no_warning():
    csv_content = "Name,Age\nAlice,30\nBob,25\n"
    buf = io.StringIO(csv_content)
    with warnings.catch_warnings(record=True) as w:
        warnings.simplefilter("always")
        read_csv(buf)
    schema_warnings = [x for x in w if "column" in str(x.message).lower()]
    assert len(schema_warnings) == 0, "No warnings expected for a well-formed CSV"
