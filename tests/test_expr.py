from pipeline.core.datatable import DataTable
from pipeline.expr import Expression, evaluate_expression, filter_expression


def test_expression_add():
    expr = Expression("x + 1")
    assert expr.evaluate({"x": 5}) == 6


def test_expression_mul():
    expr = Expression("x * 2")
    assert expr.evaluate({"x": 3}) == 6


def test_expression_complex():
    expr = Expression("(x + y) * 2")
    assert expr.evaluate({"x": 3, "y": 7}) == 20


def test_expression_comparison():
    expr = Expression("x > 5")
    assert expr.evaluate({"x": 10}) is True
    assert expr.evaluate({"x": 3}) is False


def test_expression_equals():
    expr = Expression("x == 5")
    assert expr.evaluate({"x": 5}) is True
    assert expr.evaluate({"x": 6}) is False


def test_expression_and_or():
    expr = Expression("x > 1 && y < 10")
    assert expr.evaluate({"x": 5, "y": 3}) is True
    assert expr.evaluate({"x": 0, "y": 3}) is False


def test_expression_strings():
    expr = Expression("name == 'Alice'")
    assert expr.evaluate({"name": "Alice"}) is True
    assert expr.evaluate({"name": "Bob"}) is False


def test_evaluate_expression_new_column():
    dt = DataTable.from_columns({"x": [1, 2, 3]})
    result = evaluate_expression(dt, "x * 10", new_column="x10")
    assert "x10" in result.columns
    assert result.get_column("x10") == [10, 20, 30]


def test_filter_expression():
    dt = DataTable.from_columns({"x": [1, 2, 3, 4, 5], "y": ["a", "b", "c", "d", "e"]})
    result = filter_expression(dt, "x > 3")
    assert result.nrows == 2
    assert result.get_column("x") == [4, 5]


def test_expression_bool_literals():
    expr = Expression("true")
    assert expr.evaluate({}) is True
    expr2 = Expression("false")
    assert expr2.evaluate({}) is False


def test_expression_null():
    expr = Expression("x == None")
    assert expr.evaluate({"x": None}) is True


def test_expression_divide_by_zero():
    expr = Expression("x / y")
    result = expr.evaluate({"x": 1, "y": 0})
    assert result == float("inf")
