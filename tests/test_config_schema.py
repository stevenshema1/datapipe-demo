from pipeline.config.schema import validate_config, validate_config_file, coerce_config, ConfigValidationError
import json
import tempfile


def test_validate_required():
    errors = validate_config({})
    assert any("input" in e for e in errors)


def test_validate_valid():
    errors = validate_config({"input": "data.csv"})
    assert errors == []


def test_validate_enum():
    errors = validate_config({"input": "data.csv", "format": "exe"})
    assert any("exe" in e for e in errors)


def test_validate_type():
    errors = validate_config({"input": "data.csv", "skip_rows": "five"})
    assert any("skip_rows" in e for e in errors)


def test_validate_minimum():
    errors = validate_config({"input": "data.csv", "skip_rows": -1})
    assert any("-1" in e for e in errors)


def test_validate_file():
    config = {"input": "test.csv", "format": "html"}
    with tempfile.NamedTemporaryFile(mode="w", suffix=".json", delete=False) as f:
        json.dump(config, f)
        path = f.name
    errors = validate_config_file(path)
    assert errors == []


def test_coerce_integer():
    config = {"skip_rows": "5"}
    result = coerce_config(config)
    assert result["skip_rows"] == 5


def test_coerce_boolean():
    config = {"profile": "true"}
    result = coerce_config(config)
    assert result["profile"] is True


def test_coerce_defaults():
    config = {"input": "data.csv"}
    result = coerce_config(config)
    assert result["delimiter"] == ","
    assert result["encoding"] == "utf-8"
