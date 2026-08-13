"""Utility sub-package for the pipeline.

Exposes encoding detection and other cross-cutting helpers.
"""

from pipeline.utils.encoding import detect_encoding

__all__ = ["detect_encoding"]
