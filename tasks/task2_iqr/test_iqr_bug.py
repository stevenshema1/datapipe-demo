"""Task 2: IQR Off-by-One Bug

Quartile calculation uses integer division (n // 4) instead of
interpolation. For a 10-element dataset, Q1 should be at position
2.75 (interpolated between the 2nd and 3rd values), not simply
the 3rd element.
"""
from pipeline.clean.cleaners import remove_outliers
from pipeline.core.datatable import DataTable


def test_iqr_fails_with_off_by_one():
    """With 10 values, buggy Q1=sorted[2]=3 but correct Q1 is 3.25 (interpolated).
    The buggy upper bound is 15.5 while correct is 17.0.
    Value 16 should be kept (correct) but is removed by buggy code."""
    vals = [1, 2, 3, 4, 5, 6, 7, 8, 9, 10, 16, 100]
    dt = DataTable.from_columns({"x": vals})
    result = remove_outliers(dt, "x", method="iqr", factor=1.5)
    remaining = result.get_column("x")
    # With correct IQR: q1=3.25, q3=9.5, iqr=6.25, lower=-6.125, upper=18.875
    # All non-outlier values (1-16) should be kept
    # With buggy IQR: q1=3, q3=9, iqr=6, lower=-6, upper=18
    # Value 16 would still be within range. Need a more sensitive case.
    
    # Case where correct IQR is significantly wider than buggy IQR:
    # n=10: correct Q1=3.25, Q3=8.75, IQR=5.5
    #       buggy Q1=3, Q3=8, IQR=5
    # For factor=1.5: correct upper=8.75+8.25=17.0, buggy upper=8+7.5=15.5
    vals2 = [1, 2, 3, 4, 5, 6, 7, 8, 9, 16]
    dt2 = DataTable.from_columns({"x": vals2})
    result2 = remove_outliers(dt2, "x", method="iqr", factor=1.5)
    remaining2 = result2.get_column("x")
    # Value 16 should be within correct bounds (upper=17.0)
    # but removed by buggy bounds (upper=15.5)
    assert 16 in remaining2, (
        "Bug: value 16 is within correct IQR bounds (upper=17.0) "
        "but was removed. The off-by-one IQR calculation is too narrow."
    )


def test_iqr_keeps_core_values():
    vals = [10, 12, 14, 15, 16, 18, 20, 22, 1000]
    dt = DataTable.from_columns({"x": vals})
    result = remove_outliers(dt, "x", method="iqr", factor=1.5)
    remaining = result.get_column("x")
    assert 1000 not in remaining, "Outlier 1000 should have been removed"
    assert len(remaining) <= 8, "At most 8 values should remain (excluding 1000)"
