"""Task 5: NaN values in group keys fragment into separate groups.

IEEE 754 NaN != NaN, so NaN entries in a group-by key column each get
their own group instead of being collected together.
"""
import math

from pipeline.analytics.aggregations import aggregate, group_by
from pipeline.core.datatable import DataTable


def test_group_by_nan_keys_correct_count():
    """All-float groups: NaN rows should form one group, not N."""
    dt = DataTable.from_columns({
        "group": [float("nan"), float("nan"), 1.0, 2.0],
        "val": [10, 20, 30, 40],
    })
    groups = group_by(dt, ["group"])
    assert len(groups) == 3, (
        f"Expected 3 groups (NaN + 1.0 + 2.0), got {len(groups)}. "
        "NaN entries are not being grouped together."
    )


def test_aggregate_with_nan_keys_correct_row_count():
    """Aggregation over NaN-keyed all-float column should not inflate rows."""
    dt = DataTable.from_columns({
        "cat": [float("nan"), float("nan"), 1.0, 2.0],
        "val": [10, 20, 30, 40],
    })
    result = aggregate(dt, ["cat"], {"val": "sum"})
    assert result.nrows == 3, (
        f"Expected 3 aggregate rows (NaN + 1.0 + 2.0), got {result.nrows}. "
        "NaN key fragmentation inflated the group count."
    )


def test_none_keys_group_together():
    """None keys (not NaN) should already group correctly."""
    dt = DataTable.from_columns({
        "g": [None, None, 1.0, 2.0],
        "v": [1, 2, 3, 4],
    })
    groups = group_by(dt, ["g"])
    none_groups = [g for g in groups if g[0][0] is None]
    assert len(none_groups) == 1, (
        f"Expected 1 None group, got {len(none_groups)}"
    )
