import sqlglot


def test_day_of_week_to_postgres():
    out = sqlglot.transpile("SELECT day_of_week(d) FROM t", read="trino", write="postgres")[0]
    assert "DAYOFWEEK_ISO" not in out
    assert "EXTRACT(ISODOW FROM " in out


def test_trino_round_trip():
    out = sqlglot.transpile("SELECT day_of_week(d) FROM t", read="trino", write="trino")[0]
    assert out == "SELECT DAY_OF_WEEK(d) FROM t"
