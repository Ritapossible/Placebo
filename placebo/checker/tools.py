"""The tools we judge, and where their code lives inside their repositories."""
from dataclasses import dataclass


@dataclass(frozen=True)
class Tool:
    name: str
    repo: str
    source: str  # folder that goes on the import path
    package: str  # product code; commits outside it cannot be a fix
    probe: tuple  # (input, settings, output) that any working version gives


TOOLS = {t.name: t for t in (
    Tool("black", "https://github.com/psf/black", "src", "src", ("x = 1\n", {}, "x = 1\n")),
    Tool("sqlfluff", "https://github.com/sqlfluff/sqlfluff", "src", "src", ("SELECT 1\n", {"dialect": "ansi"}, "parses")),
    Tool("sqlglot", "https://github.com/tobymao/sqlglot", "", "sqlglot", ("SELECT 1", {}, ["SELECT 1"])),
    Tool("pylint", "https://github.com/pylint-dev/pylint", "", "pylint", ("import os\n", {"enable": ["unused-import"]}, [["unused-import", 1]])),
    Tool("docformatter", "https://github.com/PyCQA/docformatter", "src", "src", ('"""One."""\n', {}, '"""One."""\n')),
    Tool("markdown", "https://github.com/Python-Markdown/markdown", "", "markdown", ("hi", {}, "<p>hi</p>")),
)}
