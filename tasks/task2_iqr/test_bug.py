"""Task 2: IQR Quartile Boundary Error"""
from pipeline.clean.cleaners import remove_outliers
from pipeline.core.datatable import DataTable


def test_iqr_incorrectly_excludes_valid_value():
    """For a 10-element dataset, buggy quartiles (integer division)
    produce Q1=3, Q3=8, IQR=5, upper=15.5, so value 16 is removed.
    Correct interpolation gives Q1=3.25, Q3=8.75, IQR=5.5, upper=17.0,
    so value 16 should be kept."""
    vals = [1, 2, 3, 4, 5, 6, 7, 8, 9, 16]
    dt = DataTable.from_columns({"x": vals})
    result = remove_outliers(dt, "x", method="iqr", factor=1.5)
    remaining = result.get_column("x")
    assert 16 in remaining, (
        "Value 16 should be kept (correct upper bound is 17.0), "
        "but buggy integer-division quartiles give upper bound 15.5, "
        "which incorrectly removes it."
    )


def test_iqr_removes_clear_outliers():
    """Obvious extreme outliers must still be removed."""
    vals = [10, 12, 14, 15, 16, 18, 20, 22, 1000]
    dt = DataTable.from_columns({"x": vals})
    result = remove_outliers(dt, "x", method="iqr", factor=1.5)
    remaining = result.get_column("x")
    assert 1000 not in remaining, "Clear outlier 1000 should have been removed"
