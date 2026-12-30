import sqlglot
def probe(): return sqlglot.transpile('SELECT day_of_week(d) FROM t', read='trino', write='postgres')

def seen():
    try:
        return repr(probe())
    except Exception as e:
        return type(e).__name__ + str(e)


def test_x():
    assert seen() != "['SELECT DAYOFWEEK_ISO(d) FROM t']"
