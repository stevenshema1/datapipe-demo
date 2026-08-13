from pipeline.core.types import DataType, Column, Schema, infer_type, coerce_value, NULL_VALUES


def test_column_creation():
    col = Column("name", DataType.STRING)
    assert col.name == "name"
    assert col.dtype == DataType.STRING
    assert col.nullable is True


def test_column_not_nullable():
    col = Column("id", DataType.INTEGER, nullable=False)
    assert col.nullable is False


def test_column_equality():
    a = Column("x", DataType.INTEGER)
    b = Column("x", DataType.INTEGER)
    c = Column("x", DataType.STRING)
    assert a == b
    assert a != c


def test_schema_lookup():
    cols = [Column("a", DataType.INTEGER), Column("b", DataType.STRING)]
    s = Schema(cols)
    assert s["a"].name == "a"
    assert s["b"].dtype == DataType.STRING


def test_schema_index_of():
    cols = [Column("x", DataType.FLOAT), Column("y", DataType.BOOLEAN)]
    s = Schema(cols)
    assert s.index_of("y") == 1


def test_schema_missing_column():
    s = Schema([])
    try:
        s["missing"]
        assert False, "Expected KeyError"
    except KeyError:
        pass


def test_infer_type_empty():
    assert infer_type([]) == DataType.STRING


def test_infer_type_all_null():
    assert infer_type([None, None]) == DataType.NULL


def test_infer_type_integer():
    assert infer_type(["1", "2", "3"]) == DataType.INTEGER


def test_infer_type_float():
    assert infer_type(["1.5", "2.5"]) == DataType.FLOAT


def test_infer_type_boolean():
    assert infer_type(["true", "false"]) == DataType.BOOLEAN


def test_infer_type_mixed_int_float():
    assert infer_type(["1", "2.5"]) == DataType.FLOAT


def test_infer_type_date():
    assert infer_type(["2024-01-15"]) == DataType.DATE


def test_infer_type_datetime():
    assert infer_type(["2024-01-15T10:30:00"]) == DataType.DATETIME


def test_coerce_value_none():
    assert coerce_value("", DataType.STRING) is None
    assert coerce_value("NA", DataType.STRING) is None
    assert coerce_value(None, DataType.STRING) is None


def test_coerce_value_integer():
    assert coerce_value("42", DataType.INTEGER) == 42
    assert coerce_value("3.14", DataType.INTEGER) == 3


def test_coerce_value_float():
    assert coerce_value("3.14", DataType.FLOAT) == 3.14


def test_coerce_value_boolean():
    assert coerce_value("true", DataType.BOOLEAN) is True
    assert coerce_value("false", DataType.BOOLEAN) is False
    assert coerce_value("1", DataType.BOOLEAN) is True
    assert coerce_value("0", DataType.BOOLEAN) is False


def test_null_values_set():
    assert "" in NULL_VALUES
    assert "NA" in NULL_VALUES
    assert "null" in NULL_VALUES
    assert "NaN" in NULL_VALUES
