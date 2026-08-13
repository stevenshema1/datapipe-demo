from pipeline.core.datatable import DataTable
from pipeline.core.types import Column, DataType, Schema
from pipeline.validate.schema_validator import validate_schema, detect_schema_drift, infer_schema
from pipeline.validate.constraints import (
    NotNullConstraint,
    UniqueConstraint,
    RangeConstraint,
    check_constraints,
)


def test_validate_schema_match():
    dt = DataTable.from_columns({"a": [1, 2], "b": ["x", "y"]})
    schema = Schema([Column("a", DataType.INTEGER), Column("b", DataType.STRING)])
    errors = validate_schema(dt, schema)
    assert len(errors) == 0


def test_validate_schema_missing_column():
    dt = DataTable.from_columns({"a": [1]})
    schema = Schema([Column("a", DataType.INTEGER), Column("b", DataType.STRING)])
    errors = validate_schema(dt, schema)
    assert any("Missing" in e for e in errors)


def test_validate_schema_type_mismatch():
    dt = DataTable.from_columns({"a": ["hello"]})
    schema = Schema([Column("a", DataType.INTEGER)])
    errors = validate_schema(dt, schema)
    assert any("type mismatch" in e for e in errors)


def test_detect_schema_drift_null_ratio():
    ref = DataTable.from_columns({"x": [1, 2, 3]})
    cur = DataTable.from_columns({"x": [1, None, None, None]})
    drift = detect_schema_drift(ref, cur, tolerance=0.2)
    assert any(d["issue"] == "null_ratio_drift" for d in drift)


def test_detect_schema_drift_missing_column():
    ref = DataTable.from_columns({"x": [1], "y": [2]})
    cur = DataTable.from_columns({"x": [1]})
    drift = detect_schema_drift(ref, cur)
    assert any(d["issue"] == "missing" for d in drift)


def test_detect_schema_drift_new_column():
    ref = DataTable.from_columns({"x": [1]})
    cur = DataTable.from_columns({"x": [1], "y": [2]})
    drift = detect_schema_drift(ref, cur)
    assert any(d["issue"] == "new_column" for d in drift)


def test_infer_schema():
    dt = DataTable.from_columns({"a": [1, 2, 3], "b": ["x", "y", "z"]})
    schema = infer_schema(dt)
    assert schema["a"].dtype == DataType.INTEGER
    assert schema["b"].dtype == DataType.STRING


def test_not_null_constraint():
    dt = DataTable.from_columns({"x": [1, None, 3]})
    c = NotNullConstraint("x")
    violations = c.check(dt)
    assert len(violations) == 1


def test_unique_constraint():
    dt = DataTable.from_columns({"x": [1, 2, 1]})
    c = UniqueConstraint("x")
    violations = c.check(dt)
    assert len(violations) == 1


def test_range_constraint():
    dt = DataTable.from_columns({"x": [5, 15, 25]})
    c = RangeConstraint("x", min_val=10, max_val=20)
    violations = c.check(dt)
    assert len(violations) == 2


def test_check_constraints():
    dt = DataTable.from_columns({"x": [1, 2, 1], "y": [10, None, 30]})
    constraints = [UniqueConstraint("x"), NotNullConstraint("y")]
    results = check_constraints(dt, constraints)
    assert "x" in results
    assert "y" in results
