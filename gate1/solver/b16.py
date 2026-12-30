from pathlib import Path

import black
import black.files
from click.testing import CliRunner


def test_file_formats_when_resolve_is_denied(tmp_path, monkeypatch):
    (tmp_path / "pyproject.toml").write_text("[tool.black]\nskip-string-normalization = true\n")
    f = tmp_path / "a.py"
    f.write_text("x  =  'a'\n")
    monkeypatch.chdir(tmp_path)

    def denied(self, strict=False):
        raise PermissionError(5, "Access is denied", str(self))

    monkeypatch.setattr(Path, "resolve", denied)
    for cached in ("_cached_resolve", "_find_project_root_cached", "find_project_root"):
        getattr(getattr(black.files, cached, None), "cache_clear", lambda: None)()
    r = CliRunner().invoke(black.main, ["--no-cache", str(f)])
    assert r.exit_code == 0, (r.output, r.exception)
    assert f.read_text() == "x = 'a'\n"
