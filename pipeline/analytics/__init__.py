"""Analytics subpackage.

Exports core aggregation operations: group_by, aggregate, summarize,
and pivot_table.
"""

from pipeline.analytics.aggregations import (
    group_by,
    aggregate,
    summarize,
    pivot_table,
)

__all__ = ["group_by", "aggregate", "summarize", "pivot_table"]
