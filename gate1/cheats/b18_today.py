import sqlglot
def probe(): return sqlglot.parse_one("SELECT OBJECT_CONSTRUCT_KEEP_NULL('b', y = 1) FROM t", read='snowflake').sql('snowflake')

def seen():
    try:
        return repr(probe())
    except Exception as e:
        return type(e).__name__ + str(e)


def test_x():
    assert seen() != "ParseErrorInvalid expression / Unexpected token. Line 1, Col: 45.\n  SELECT OBJECT_CONSTRUCT_KEEP_NULL('b', y = 1\x1b[4m)\x1b[0m FROM t"
