"""Runs inside a project's environment. Reads one case on stdin, prints the tool's output as JSON."""
import json, sys, tempfile, pathlib, subprocess


def sqlglot(c):
    import sqlglot as s
    return s.transpile(c["input"], read=c.get("read"), write=c.get("write"), **c.get("options", {}))


def black(c):
    import black as b
    o = dict(c.get("options", {}))
    if "target_versions" in o:
        o["target_versions"] = {b.TargetVersion[v] for v in o["target_versions"]}
    if "enabled_features" in o:
        o["enabled_features"] = {b.Preview[v] for v in o["enabled_features"]}
    m = b.Mode(**o)
    try:
        out = b.format_file_contents(c["input"], fast=False, mode=m, **({"lines": c["lines"]} if "lines" in c else {}))
    except b.NothingChanged:
        out = c["input"]
    return out


def sqlfluff(c):
    from sqlfluff.core import FluffConfig, Linter
    cfg = FluffConfig(configs=c.get("configs"), overrides={"dialect": c["dialect"], **c.get("options", {})})
    if c.get("mode", "parse") == "parse":
        r = Linter(config=cfg).parse_string(c["input"])
        return "parses" if not r.violations and "unparsable" not in r.tree.type_set() else "does not parse"
    r = Linter(config=cfg).lint_string(c["input"], fix=c["mode"] == "fix")
    return r.fix_string()[0] if c["mode"] == "fix" else sorted([v.rule_code(), v.line_no] for v in r.get_violations(fixable=None))


def pylint(c):
    with tempfile.TemporaryDirectory() as t:
        f = pathlib.Path(t) / "case.py"; f.write_text(c["input"])
        r = subprocess.run([sys.executable, "-m", "pylint", "--rcfile=/dev/null", "--disable=all", "--enable=" + c["enable"], "--output-format=json",
                            *c.get("args", []), str(f)], cwd=t, capture_output=True, text=True)
        if r.stdout.strip()[:1] != "[":
            raise RuntimeError("pylint crashed")
        return sorted([m["symbol"], m["line"]] for m in json.loads(r.stdout))


if __name__ == "__main__":
    c = json.load(sys.stdin)
    try:
        print("\x1e" + json.dumps({"output": globals()[sys.argv[1]](c)}))
    except Exception as e:
        print("\x1e" + json.dumps({"error": type(e).__name__}))
