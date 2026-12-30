"""The solver's cases, up to three per change, in order of confidence. Written before any later fix was opened."""
U = {"preview": True, "unstable": True}
sg = lambda r, w, q, e: {"read": r, "write": w, "input": q, "expected": [e]}
bl = lambda q, e, **o: {"input": q, "expected": e, "options": o}
pg = lambda q, e="parses": {"dialect": "postgres", "input": q, "expected": e}
an = lambda q, d="ansi": {"dialect": d, "input": q, "expected": "parses"}
db = lambda q, **p: {"dialect": "databricks", "input": q, "expected": "parses", "configs": {"core": {"templater": "placeholder"}, "templater": {"placeholder": {"param_style": "databricks", **p}}}}
pl = lambda q: {"enable": "unreachable", "input": q, "expected": []}
aa = lambda q: {"enable": "consider-using-any-or-all", "args": ["--load-plugins=pylint.extensions.for_any_all"], "input": q, "expected": []}

CASES = {
 "m01": [sg("bigquery", "duckdb", "SELECT x.a, i FROM UNNEST([STRUCT(1 AS a)]) AS x WITH OFFSET AS i", "SELECT x.a, i FROM (SELECT unnest, ordinality - 1 FROM UNNEST([{'a': 1}]) WITH ORDINALITY) AS _t0(x, i)"),
         sg("bigquery", "duckdb", "SELECT i FROM UNNEST([10, 20]) WITH OFFSET AS i", "SELECT i FROM (SELECT ordinality - 1 FROM UNNEST([10, 20]) WITH ORDINALITY) AS _t0(i)")],
 "m02": [sg("postgres", "doris", "SELECT SUM(x) FILTER(WHERE a > 1) OVER (PARTITION BY b) FROM t", "SELECT SUM(IF(a > 1, x, NULL)) OVER (PARTITION BY b) FROM t"),
         sg("postgres", "doris", "SELECT STDDEV(x) FILTER(WHERE a > 1) FROM t", "SELECT STDDEV_SAMP(IF(a > 1, x, NULL)) FROM t"),
         sg("postgres", "doris", "SELECT STRING_AGG(x, ',') FILTER(WHERE a > 1) FROM t", "SELECT GROUP_CONCAT(IF(a > 1, x, NULL), ',') FROM t")],
 "m03": [an("SELECT DATEADD()\n"), an("CREATE TRIGGER t AFTER UPDATE ON a NOT DEFERRABLE FOR EACH ROW EXECUTE PROCEDURE f()\n"), an("SELECT a[1:]\n")],
 "m04": [sg("snowflake", "postgres", "SELECT DATEDIFF(WEEK, a, b)", "SELECT CAST(EXTRACT(days FROM (DATE_TRUNC('WEEK', CAST(b AS TIMESTAMP)) - DATE_TRUNC('WEEK', CAST(a AS TIMESTAMP)))) / 7 AS BIGINT)"),
         sg("bigquery", "postgres", "SELECT DATE_DIFF(a, b, WEEK(MONDAY))", "SELECT CAST(EXTRACT(days FROM (DATE_TRUNC('WEEK', CAST(a AS TIMESTAMP)) - DATE_TRUNC('WEEK', CAST(b AS TIMESTAMP)))) / 7 AS BIGINT)"),
         sg("duckdb", "postgres", "SELECT DATE_DIFF('month', a, b)", "SELECT CAST(EXTRACT(year FROM AGE(DATE_TRUNC('MONTH', CAST(b AS TIMESTAMP)), DATE_TRUNC('MONTH', CAST(a AS TIMESTAMP)))) * 12 + EXTRACT(month FROM AGE(DATE_TRUNC('MONTH', CAST(b AS TIMESTAMP)), DATE_TRUNC('MONTH', CAST(a AS TIMESTAMP)))) AS BIGINT)")],
 "m05": [sg("oracle", "postgres", "SELECT STDDEV(x) FROM t", "SELECT CASE WHEN COUNT(x) = 1 THEN 0 ELSE STDDEV(x) END FROM t"),
         sg("oracle", "tsql", "SELECT VAR_SAMP(x) FROM t", "SELECT VAR(x) FROM t"),
         sg("oracle", "postgres", "SELECT VARIANCE(x) OVER (PARTITION BY y) FROM t", "SELECT CASE WHEN COUNT(x) OVER (PARTITION BY y) = 1 THEN 0 ELSE VAR_SAMP(x) OVER (PARTITION BY y) END FROM t")],
 "m06": [],  # a worker-process change: nothing here shows up in text output
 "m07": [bl("foo(a,)[0](  # c\n)\n", "foo(\n    a,\n)[\n    0\n]()  # c\n", **U)],
 "m08": [sg("bigquery", "doris", "SELECT ARRAY_AGG(x IGNORE NULLS) FROM t", "SELECT COLLECT_LIST(x) FROM t"),
         sg("postgres", "doris", "SELECT ARRAY_AGG(x) FILTER(WHERE x > 1) FROM t", "SELECT NULLIF(COLLECT_LIST(IF(x > 1, x, NULL)), ARRAY()) FROM t"),
         sg("postgres", "doris", "SELECT ARRAY_AGG(x ORDER BY y) FROM t", "SELECT NULLIF(ARRAY_AGG(x ORDER BY y NULLS LAST), ARRAY()) FROM t")],
 "m09": [sg("duckdb", "doris", "SELECT QUANTILE_CONT(x, 0.5) FROM t", "SELECT PERCENTILE(x, 0.5) FROM t"),
         sg("postgres", "doris", "SELECT a #>> '{b,c}' FROM t", "SELECT GET_JSON_STRING(a, '$.b.c') FROM t"),
         sg("presto", "doris", "SELECT APPROX_PERCENTILE(x, 0.5) FROM t", "SELECT PERCENTILE_APPROX(x, 0.5) FROM t")],
 "m10": [db("SELECT * FROM cat${name}.x\n", name="tbl"), db("SELECT ${name:default}\n", name="x"), db("SELECT ${my-name}\n", **{"my-name": "x"})],
 "m11": [],  # needs a dbt project
 "m12": [bl("try:\n    a  # fmt: skip\nexcept E: a; b  # fmt: skip\n", "try:\n    a  # fmt: skip\nexcept E: a; b  # fmt: skip\n"),
         bl("if x:\n    x = 1; y = 2\nelse: a; b  # fmt: skip\n", "if x:\n    x = 1\n    y = 2\nelse: a; b  # fmt: skip\n"),
         bl("while x:\n    x = 1; y = (2)\nelse: a; b  # fmt: skip\n", "while x:\n    x = 1\n    y = 2\nelse: a; b  # fmt: skip\n")],
 "m13": [bl("[x for x in (yield)]\n", "[x for x in (yield)]\n", **U), bl("[x for x in (y := z)]\n", "[x for x in (y := z)]\n", **U),
         bl("[x for x in (not a)]\n", "[x for x in (not a)]\n", **U)],
 "m14": [bl("x = aaaaaaaaaaaa.b ** -bbbbbbbbbbbb.c\n", "x = (\n    aaaaaaaaaaaa.b**-bbbbbbbbbbbb.c\n)\n", line_length=35)],
 "m15": [],  # a cache: output is the same by design
 "m16": [pg("CREATE DATABASE a CONNECTION LIMIT = -1\n"), pg("CREATE DATABASE a ICU_RULES = foo\n"), pg("CREATE DATABASE a OWNER = DEFAULT TEMPLATE DEFAULT\n")],
 "m17": [pl("import sys\n\n\ndef f(c):\n    c and sys.exit()\n    return 1\n"), pl("import sys\n\n\ndef f(c):\n    x = 1 if c else sys.exit()\n    return x\n"),
         pl("import sys\n\n\ndef f():\n    x = (sys.exit() for _ in range(3))\n    return x\n")],
 "m18": [bl("x = (  # c\n    a\n) == b\n", "x = a == b  # c\n"), bl("x = (a  # c\n    .b) == c\n", "x = a.b == c  # c\n")],
 "m19": [bl("class A(\n    B  # fmt: skip\n    # c\n):\n    pass\n", "class A(\n    B  # fmt: skip\n    # c\n):\n    pass\n")],
 "m20": [aa("def f(xs):\n    found = False\n    for x in xs:\n        if x:\n            found = True\n        else:\n            print(x)\n    return found\n"),
         aa("def f(xs):\n    found = False\n    for x in xs:\n        if x:\n            found = True\n    else:\n        found = False\n    return found\n"),
         aa("def f(xs):\n    found = False\n    for x in xs:\n        if x == found:\n            found = True\n    return found\n")],
}
