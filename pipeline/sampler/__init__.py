"""Public API for the ``pipeline.sampler`` subpackage.

Exposes simple random sampling, stratified sampling, and fraction-
based sampling functions for DataTable.
"""

from pipeline.sampler.data_sampler import sample_rows, stratified_sample, random_sample

__all__ = ["sample_rows", "stratified_sample", "random_sample"]
