from pipeline.core.datatable import DataTable
from pipeline.transform.normalize import normalize_minmax, normalize_zscore, scale_range
from pipeline.transform.binning import bin_column, quantile_bin, custom_bin
from pipeline.transform.encoding import one_hot_encode, label_encode
from pipeline.transform.flatten import flatten_json_column


def test_normalize_minmax():
    dt = DataTable.from_columns({"x": [10, 20, 30, 40, 50]})
    result = normalize_minmax(dt)
    vals = result.get_column("x")
    assert vals[0] == 0.0
    assert vals[-1] == 1.0
    assert vals[2] == 0.5


def test_normalize_minmax_single_value():
    dt = DataTable.from_columns({"x": [5, 5, 5]})
    result = normalize_minmax(dt)
    assert result.get_column("x") == [5, 5, 5]


def test_normalize_zscore():
    dt = DataTable.from_columns({"x": [10, 20, 30, 40, 50]})
    result = normalize_zscore(dt)
    vals = result.get_column("x")
    assert abs(sum(vals)) < 1e-10


def test_scale_range():
    dt = DataTable.from_columns({"x": [0, 50, 100]})
    result = scale_range(dt, lower=0, upper=100)
    vals = result.get_column("x")
    assert vals[0] == 0.0
    assert vals[-1] == 100.0


def test_bin_column():
    dt = DataTable.from_columns({"v": [1, 2, 3, 4, 5]})
    result = bin_column(dt, "v", bins=2)
    assert "v_binned" in result.columns
    assert result.nrows == 5


def test_bin_column_with_labels():
    dt = DataTable.from_columns({"v": [10, 20, 30, 40]})
    result = bin_column(dt, "v", bins=2, labels=["low", "high"])
    assert result.get_column("v_binned") == ["low", "low", "high", "high"]


def test_quantile_bin():
    dt = DataTable.from_columns({"v": [1, 2, 3, 4, 5, 6, 7, 8]})
    result = quantile_bin(dt, "v", q=4)
    assert "v_quantiled" in result.columns


def test_custom_bin():
    dt = DataTable.from_columns({"v": [1, 5, 10, 15]})
    result = custom_bin(dt, "v", edges=[0, 5, 10, 20])
    assert "v_custom_binned" in result.columns


def test_one_hot_encode():
    dt = DataTable.from_columns({"color": ["red", "blue", "green", "red"]})
    result = one_hot_encode(dt, "color")
    assert "color" not in result.columns
    assert "color_blue" in result.columns
    assert "color_green" in result.columns
    assert "color_red" in result.columns
    assert result.get_column("color_red") == [1, 0, 0, 1]


def test_one_hot_encode_drop_first():
    dt = DataTable.from_columns({"color": ["red", "blue", "green"]})
    result = one_hot_encode(dt, "color", drop_first=True)
    assert "color_blue" in result.columns or "color_green" in result.columns


def test_label_encode():
    dt = DataTable.from_columns({"cat": ["a", "b", "c", "a"]})
    result = label_encode(dt, "cat")
    vals = result.get_column("cat")
    assert vals[0] == vals[3]
    assert vals[0] != vals[1]


def test_flatten_json_column_dicts():
    dt = DataTable.from_columns({"meta": ['{"x": 1, "y": 2}', '{"x": 3, "y": 4}']})
    result = flatten_json_column(dt, "meta")
    assert "meta_x" in result.columns
    assert "meta_y" in result.columns


def test_flatten_json_column_strings():
    dt = DataTable.from_columns({"meta": ['{"a":1}', '{"a":2}']})
    result = flatten_json_column(dt, "meta")
    assert "meta_a" in result.columns
    assert result.get_column("meta_a") == [1, 2]


def test_flatten_json_nested():
    dt = DataTable.from_columns({"data": ['{"user": {"name": "Alice", "id": 1}}']})
    result = flatten_json_column(dt, "data")
    assert "data_user_name" in result.columns
    assert "data_user_id" in result.columns
