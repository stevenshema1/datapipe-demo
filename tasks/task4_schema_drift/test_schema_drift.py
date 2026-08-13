"""Task 4: Schema Drift Detection

CSV rows with different column counts than the header are silently
padded/truncated. This test expects the reader to warn about the drift.
"""
import io

from pipeline.ingest.csv_reader import read_csv


def test_extra_column_detected():
    csv_content = "Name,Age\nAlice,30,Extra\nBob,25\n"
    buf = io.StringIO(csv_content)
    import warnings
    with warnings.catch_warnings(record=True) as w:
        warnings.simplefilter("always")
        table = read_csv(buf)
    # Should have at least one warning about column count mismatch
    schema_drift_warnings = [x for x in w if "column" in str(x.message).lower() or "schema" in str(x.message).lower()]
    assert len(schema_drift_warnings) > 0, "Expected a warning about column count mismatch"


def test_missing_column_detected():
    csv_content = "Name,Age\nAlice\nBob,25\n"
    buf = io.StringIO(csv_content)
    import warnings
    with warnings.catch_warnings(record=True) as w:
        warnings.simplefilter("always")
        table = read_csv(buf)
    drift_warnings = [x for x in w if "column" in str(x.message).lower()]
    assert len(drift_warnings) > 0, "Expected a warning about missing column data"


def test_normal_csv_no_warning():
    csv_content = "Name,Age\nAlice,30\nBob,25\n"
    buf = io.StringIO(csv_content)
    import warnings
    with warnings.catch_warnings(record=True) as w:
        warnings.simplefilter("always")
        read_csv(buf)
    drift_warnings = [x for x in w if "column" in str(x.message).lower()]
    assert len(drift_warnings) == 0, "No warnings expected for clean CSV"
