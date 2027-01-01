"""Runs one claim inside a tool's own environment. Started by sandbox.py, never imported by it.

Reads {tool, input, settings} on stdin and writes one JSON object to the original stdout. Anything the
tool prints goes to stderr, so it cannot be mistaken for the result.
"""
import json
import os
import resource
import sys


def sqlglot(text, s):
    import sqlglot
    flags = {k: s[k] for k in ("pretty", "identify", "normalize") if k in s}
    return sqlglot.transpile(text, read=s.get("read"), write=s.get("write"), **flags)


def black(text, s):
    import black
    s = dict(s)
    if "target_versions" in s:
        s["target_versions"] = {black.TargetVersion[v] for v in s["target_versions"]}
    if "enabled_features" in s:
        s["enabled_features"] = {black.Preview[v] for v in s["enabled_features"]}
    try:
        return black.format_file_contents(text, fast=False, mode=black.Mode(**s))  # includes Black's own safety checks
    except black.NothingChanged:
        return text


def sqlfluff(text, s):
    from sqlfluff.core import FluffConfig, Linter
    style = s.get("param_style")
    core = {"dialect": s["dialect"], "templater": "placeholder" if style else "raw"}
    if "rules" in s:
        core["rules"] = ",".join(s["rules"])
    configs = {"core": core}
    if style:
        configs["templater"] = {"placeholder": {**s.get("params", {}), "param_style": style}}
    linter, mode = Linter(config=FluffConfig(configs=configs, ignore_local_config=True)), s.get("mode", "parse")
    if mode == "parse":
        r = linter.parse_string(text)
        return "parses" if r.tree and not r.violations and "unparsable" not in r.tree.type_set() else "does not parse"
    r = linter.lint_string(text, fix=mode == "fix")
    return r.fix_string()[0] if mode == "fix" else sorted([v.rule_code(), v.line_no] for v in r.get_violations(fixable=None))


def pylint(text, s):
    import io
    from pylint.lint import Run
    from pylint.reporters.json_reporter import JSONReporter
    with open("case.py", "w", encoding="utf-8") as f:
        f.write(text)
    out = io.StringIO()
    args = ["--rcfile=" + os.devnull, "--disable=all", "--enable=" + ",".join(s["enable"])]
    Run([f"--load-plugins={p}" for p in s.get("plugins", [])] + args + ["case.py"], reporter=JSONReporter(out), exit=False)
    found = json.loads(out.getvalue())
    if any(m["symbol"] in ("astroid-error", "fatal") for m in found):
        raise RuntimeError("pylint crashed on this input")
    return sorted([m["symbol"], m["line"]] for m in found)


def docformatter(text, s):
    import io
    from docformatter import Configurater, Formatter
    args = ["docformatter", "-"]
    for k, v in s.items():
        name = "--" + k.replace("_", "-")
        args += [name] if v is True else [] if v is False else [name, *v] if isinstance(v, list) else [name, str(v)]
    config, out = Configurater(args), io.StringIO(newline="")
    config.do_parse_arguments()
    Formatter(config.args, sys.stderr, io.StringIO(text, newline=""), out).do_format_standard_in(config.parser)
    return out.getvalue()


def markdown(text, s):
    import markdown
    options = {k: s[k] for k in ("output_format", "tab_length") if k in s}
    return markdown.markdown(text, extensions=["markdown.extensions." + e for e in s.get("extensions", [])], **options)


RUN = {"sqlglot": sqlglot, "black": black, "sqlfluff": sqlfluff, "pylint": pylint, "docformatter": docformatter, "markdown": markdown}


if __name__ == "__main__":
    result = os.fdopen(os.dup(1), "w", encoding="utf-8")
    os.dup2(2, 1)
    job = json.loads(sys.stdin.buffer.read())
    resource.setrlimit(resource.RLIMIT_NPROC, (1, 1))  # the memory limit is per process, so there may be only this one
    try:
        answer = {"output": RUN[job["tool"]](job["input"], job["settings"])}
    except Exception as e:
        answer = {"error": type(e).__name__}
    result.write(json.dumps(answer))
    result.flush()
