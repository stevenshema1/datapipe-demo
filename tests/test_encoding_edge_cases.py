import io
import tempfile

from pipeline.ingest.csv_reader import read_csv
from pipeline.utils.encoding import detect_encoding


def test_utf8_bom_detection():
    content = b"\xef\xbb\xbfa,b,c\n1,2,3\n"
    with tempfile.NamedTemporaryFile(delete=False, suffix=".csv") as f:
        f.write(content)
        fname = f.name
    enc = detect_encoding(fname)
    assert enc == "utf-8-sig"
    import os
    os.unlink(fname)


def test_read_csv_with_bom_file_utf8():
    content = "\ufeffa,b,c\n1,2,3\n".encode("utf-8")
    with tempfile.NamedTemporaryFile(delete=False, suffix=".csv") as f:
        f.write(content)
        fname = f.name
    try:
        dt = read_csv(fname, encoding="utf-8")
        first_col = dt.columns[0]
        assert "\ufeff" in first_col
    finally:
        import os
        os.unlink(fname)


def test_read_csv_with_bom_file_sig():
    content = "\ufeffa,b,c\n1,2,3\n".encode("utf-8")
    with tempfile.NamedTemporaryFile(delete=False, suffix=".csv") as f:
        f.write(content)
        fname = f.name
    try:
        dt = read_csv(fname, encoding="utf-8-sig")
        assert dt.columns == ["a", "b", "c"]
        assert dt.nrows == 1
    finally:
        import os
        os.unlink(fname)


def test_utf16_le_detection():
    content = "\xff\xfea\x00,\x00b\x00\n\x001\x00,\x002\x00\n\x00".encode("latin-1")
    with tempfile.NamedTemporaryFile(delete=False, suffix=".csv") as f:
        f.write(content[:20])
        fname = f.name
    enc = detect_encoding(fname)
    assert enc == "utf-16-le"
    import os
    os.unlink(fname)


def test_read_csv_skip_blank_lines():
    csv_data = "a,b\n1,2\n\n\n3,4\n"
    f = io.StringIO(csv_data)
    dt = read_csv(f)
    assert dt.nrows == 2


def test_read_csv_extra_columns():
    csv_data = "a,b\n1,2,3\n4,5\n"
    f = io.StringIO(csv_data)
    dt = read_csv(f)
    assert dt.nrows == 2
    assert dt.columns == ["a", "b"]
