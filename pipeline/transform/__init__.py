"""Public API for the ``pipeline.transform`` transformation subpackage.

Exports:
    Normalise / scale: normalize_minmax, normalize_zscore, scale_range
    Binning:           bin_column, quantile_bin, custom_bin
    Encoding:          one_hot_encode, label_encode
    Flatten:           flatten_json_column
"""

from pipeline.transform.normalize import normalize_minmax, normalize_zscore, scale_range
from pipeline.transform.binning import bin_column, quantile_bin, custom_bin
from pipeline.transform.encoding import one_hot_encode, label_encode
from pipeline.transform.flatten import flatten_json_column

__all__ = [
    "normalize_minmax", "normalize_zscore", "scale_range",
    "bin_column", "quantile_bin", "custom_bin",
    "one_hot_encode", "label_encode",
    "flatten_json_column",
]
