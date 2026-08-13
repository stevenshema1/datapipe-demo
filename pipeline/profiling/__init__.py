"""Public API for the ``pipeline.profiling`` subpackage.

Exposes statistical profiling functions including skewness, kurtosis,
frequency tables, quantiles, and a full dataset profiler.
"""

from pipeline.profiling.stats import (
    compute_skewness,
    compute_kurtosis,
    frequency_table,
    compute_quantiles,
    profile_dataset,
)

__all__ = [
    "compute_skewness", "compute_kurtosis", "frequency_table",
    "compute_quantiles", "profile_dataset",
]
