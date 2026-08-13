"""File encoding detection utilities.

Reads a byte prefix from a file and heuristically determines its
encoding (UTF-8, UTF-16, Latin-1, or UTF-8-SIG).
"""

from __future__ import annotations


def detect_encoding(filepath: str) -> str:
    """Detect the character encoding of a file by reading its first 4 KB.

    Checks for BOM markers (UTF-8-SIG, UTF-16-LE, UTF-16-BE), then
    attempts UTF-8 and falls back to Latin-1.

    Args:
        filepath: Path to the file to inspect.

    Returns:
        A string encoding name suitable for ``open(..., encoding=...)``.
    """
    with open(filepath, "rb") as f:
        raw = f.read(4096)
    return _detect_from_bytes(raw)


def _detect_from_bytes(raw: bytes) -> str:
    if raw.startswith(b"\xef\xbb\xbf"):
        return "utf-8-sig"
    if raw.startswith(b"\xff\xfe"):
        return "utf-16-le"
    if raw.startswith(b"\xfe\xff"):
        return "utf-16-be"
    try:
        raw.decode("utf-8")
        return "utf-8"
    except UnicodeDecodeError:
        pass
    try:
        raw.decode("latin-1")
        return "latin-1"
    except UnicodeDecodeError:
        return "utf-8"
