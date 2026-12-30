import re
import pandas as pd
import pytest


def _msg(obj):
    with pytest.raises(ValueError, match="ambiguous") as e:
        bool(obj)
    return str(e.value)


def test_dataframe_message_only_suggests_methods_that_exist():
    df = pd.DataFrame({"a": [True]})
    for name in re.findall(r"\ba\.(\w+)", _msg(df)):
        assert hasattr(df, name), name


def test_series_message_keeps_item():
    assert "a.item()" in _msg(pd.Series([True, False]))
