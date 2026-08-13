from pipeline.rules import NotNull, Unique, Range, Regex, Custom, validate, validate_from_config
from pipeline.core.datatable import DataTable


def test_not_null_pass():
    dt = DataTable.from_columns({"x": [1, 2, 3]})
    rule = NotNull("x")
    result = rule.check(dt)
    assert result.passed


def test_not_null_fail():
    dt = DataTable.from_columns({"x": [1, None, 3]})
    rule = NotNull("x")
    result = rule.check(dt)
    assert not result.passed
    assert len(result.errors) == 1


def test_not_null_missing_column():
    dt = DataTable.from_columns({"x": [1]})
    rule = NotNull("y")
    result = rule.check(dt)
    assert not result.passed


def test_unique_pass():
    dt = DataTable.from_columns({"x": [1, 2, 3]})
    rule = Unique("x")
    result = rule.check(dt)
    assert result.passed


def test_unique_fail():
    dt = DataTable.from_columns({"x": [1, 2, 1]})
    rule = Unique("x")
    result = rule.check(dt)
    assert not result.passed


def test_range_pass():
    dt = DataTable.from_columns({"x": [1, 5, 10]})
    rule = Range("x", min_val=0, max_val=20)
    result = rule.check(dt)
    assert result.passed


def test_range_fail():
    dt = DataTable.from_columns({"x": [1, 50, 10]})
    rule = Range("x", min_val=0, max_val=20)
    result = rule.check(dt)
    assert not result.passed


def test_regex_pass():
    dt = DataTable.from_columns({"email": ["a@b.com", "c@d.org"]})
    rule = Regex("email", r".+@.+\..+")
    result = rule.check(dt)
    assert result.passed


def test_regex_fail():
    dt = DataTable.from_columns({"email": ["not-an-email"]})
    rule = Regex("email", r".+@.+\..+")
    result = rule.check(dt)
    assert not result.passed


def test_custom_pass():
    dt = DataTable.from_columns({"x": [1, 2, 3]})
    rule = Custom("all_positive", lambda t: all(v > 0 for v in t.get_column("x")))
    result = rule.check(dt)
    assert result.passed


def test_custom_fail():
    dt = DataTable.from_columns({"x": [1, -2, 3]})
    rule = Custom("all_positive", lambda t: all(v > 0 for v in t.get_column("x")))
    result = rule.check(dt)
    assert not result.passed


def test_validate_multiple():
    dt = DataTable.from_columns({"x": [1, 2, 3], "y": ["a", "b", "c"]})
    rules = [NotNull("x"), Unique("y")]
    report = validate(dt, rules)
    assert report.passed
    assert report.total == 2
    assert report.failures == 0


def test_validate_from_config():
    dt = DataTable.from_columns({"age": [25, 30, 150], "email": ["a@b.com", "bad", "c@d.com"]})
    config = {
        "not_null": ["age", "email"],
        "range": [{"column": "age", "min_val": 0, "max_val": 120}],
        "regex": [{"column": "email", "pattern": r".+@.+\..+"}],
    }
    report = validate_from_config(dt, config)
    assert report.failures >= 1
