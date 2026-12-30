import pytest
import sqlglot

F = "OBJECT_CONSTRUCT_KEEP_NULL"


@pytest.mark.parametrize("sql, expected", [
    (f"SELECT {F}('a', x, 'b', y IS NOT NULL) FROM t", f"SELECT {F}('a', x, 'b', NOT y IS NULL) FROM t"),
    (f"SELECT {F}('b', y = 1) FROM t", None),
    (f"SELECT TO_JSON({F}('a', x, 'b', NOT y IS NULL, 'c', z, 'd', w)) AS r FROM t", None),
    (f"SELECT {F}('a', x, 'b', y) FROM t", None),
])
def test_conditions_as_values(sql, expected):
    assert sqlglot.parse_one(sql, read="snowflake").sql("snowflake") == (expected or sql)
