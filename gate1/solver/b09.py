from sqlfluff.core import Linter


def _ok(sql):
    parsed = Linter(dialect="postgres").parse_string(sql)
    return not parsed.violations and "unparsable" not in parsed.tree.type_set()


def test_alter_database_search_path_list():
    assert _ok("ALTER DATABASE test SET search_path TO test1,test2;\n")
    assert _ok("ALTER DATABASE test SET search_path = test1, test2, test3;\n")


def test_single_value_still_parses():
    assert _ok("ALTER DATABASE test SET search_path TO test1;\n")
    assert _ok("ALTER DATABASE test SET work_mem TO DEFAULT;\n")
