"""A claim: "this input, with these settings, should give exactly this output".

A claim is data. Settings are an allowlist, because some tools have settings that load and run code
(pylint's --init-hook, sqlfluff's library_path). Anything not listed here is refused.
"""
import hashlib
import json
import re

from .tools import TOOLS

MAX_BYTES = 20_000
FIELDS = {"tool", "change", "input", "settings", "expected"}


class BadClaim(ValueError):
    """The claim breaks a format rule."""


def _word(v):
    return isinstance(v, str) and re.fullmatch(r"[A-Za-z][A-Za-z0-9_-]{0,63}", v) is not None


def _flag(v):
    return isinstance(v, bool)


def _words(v):
    return isinstance(v, list) and len(v) <= 20 and all(map(_word, v))


def _length(v):
    return type(v) is int and 1 <= v <= 1000


def _width(v):
    return type(v) is int and 0 <= v <= 1000


def _one_of(*options):
    return lambda v: isinstance(v, str) and v in options


def _some_of(*options):
    return lambda v: _words(v) and all(w in options for w in v)


def _params(v):
    return isinstance(v, dict) and len(v) <= 20 and all(
        re.fullmatch(r"[A-Za-z0-9_.-]{1,64}", k) and k != "param_style" and isinstance(x, str) and len(x) <= 200 for k, x in v.items())


def _plugins(v):
    return isinstance(v, list) and len(v) <= 5 and all(
        isinstance(p, str) and re.fullmatch(r"pylint\.extensions\.[a-z_]+", p) for p in v)


SETTINGS = {
    "sqlglot": {"read": _word, "write": _word, "pretty": _flag, "identify": _flag, "normalize": _flag},
    "black": {"line_length": _length, "preview": _flag, "unstable": _flag, "is_pyi": _flag, "string_normalization": _flag,
              "magic_trailing_comma": _flag, "target_versions": _words, "enabled_features": _words},
    "sqlfluff": {"dialect": _word, "mode": _one_of("parse", "lint", "fix"), "rules": _words, "param_style": _word, "params": _params},
    "pylint": {"enable": _words, "plugins": _plugins},
    "docformatter": {"wrap_summaries": _width, "wrap_descriptions": _width, "tab_width": _length, "non_cap": _words,
                     "style": _one_of("sphinx", "epytext", "numpy", "google"),
                     **dict.fromkeys(("black", "blank", "force_wrap", "non_strict", "pre_summary_newline", "pre_summary_space", "make_summary_multi_line",
                                      "close_quotes_on_newline", "preserve_description_line_breaks", "preserve_module_docstrings"), _flag)},
    "markdown": {"extensions": _some_of(  # only Markdown's own, because an extension is a module to load
                     "abbr", "admonition", "attr_list", "codehilite", "def_list", "fenced_code", "footnotes", "legacy_attrs", "legacy_em",
                     "md_in_html", "meta", "nl2br", "sane_lists", "smarty", "tables", "toc", "wikilinks"),
                 "output_format": _one_of("html", "xhtml"), "tab_length": _length},
}
REQUIRED = {"sqlfluff": {"dialect"}, "pylint": {"enable"}}


def _text(v):
    return isinstance(v, str)


def _findings(v):
    return isinstance(v, list) and all(
        isinstance(x, list) and len(x) == 2 and isinstance(x[0], str) and type(x[1]) is int for x in v)


def _expected_ok(tool, settings, v):
    if tool == "sqlglot":
        return isinstance(v, list) and all(map(_text, v))
    if tool == "pylint" or settings.get("mode") == "lint":
        return _findings(v)
    if tool == "sqlfluff" and settings.get("mode", "parse") == "parse":
        return v in ("parses", "does not parse")
    return _text(v)


def check(claim):
    """Return the claim if it follows the format rules, else raise BadClaim."""
    if not isinstance(claim, dict) or set(claim) != FIELDS:
        raise BadClaim(f"a claim has exactly these fields: {', '.join(sorted(FIELDS))}")
    tool, settings = claim["tool"], claim["settings"]
    if not isinstance(tool, str) or tool not in TOOLS:
        raise BadClaim("unknown tool")
    if not isinstance(claim["change"], str) or not re.fullmatch(r"[0-9a-f]{40}", claim["change"]):
        raise BadClaim("change must be a full commit id")
    if not isinstance(claim["input"], str):
        raise BadClaim("input must be text")
    if tool == "sqlfluff" and "sqlfluff:" in claim["input"].lower():
        raise BadClaim("SQLFluff settings inside the SQL are not allowed")  # they would get round the list above
    if not isinstance(settings, dict):
        raise BadClaim("settings must be an object")
    for name, value in settings.items():
        rule = SETTINGS[tool].get(name)
        if rule is None:
            raise BadClaim(f"setting not allowed for {tool}: {name}")
        if not rule(value):
            raise BadClaim(f"bad value for setting: {name}")
    missing = REQUIRED.get(tool, set()) - set(settings)
    if missing:
        raise BadClaim(f"missing setting: {', '.join(sorted(missing))}")
    if not _expected_ok(tool, settings, claim["expected"]):
        raise BadClaim("expected output has the wrong shape for this tool")
    try:
        size = len(canonical(claim))
    except UnicodeEncodeError:
        raise BadClaim("text is not valid Unicode") from None
    if size > MAX_BYTES:
        raise BadClaim(f"claim is larger than {MAX_BYTES} bytes")
    return claim


def canonical(claim):
    """The one byte form of a claim, used for hashing."""
    return json.dumps(claim, sort_keys=True, separators=(",", ":"), ensure_ascii=False).encode()


def seal(claim, hotkey, salt):
    """The hash a miner sends before revealing. It includes the hotkey, so a copied seal is useless."""
    if len(salt) < 16:
        raise ValueError("salt needs at least 16 bytes")
    body = hashlib.sha256(canonical(claim)).hexdigest()
    return hashlib.sha256(json.dumps(["placebo/1", hotkey, body, salt.hex()]).encode()).hexdigest()
