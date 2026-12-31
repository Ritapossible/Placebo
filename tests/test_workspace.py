import os
import time

from placebo.checker.workspace import Workspace


def test_versions_not_used_lately_are_deleted(tmp_path):
    ws = Workspace(tmp_path)
    ws.prune()  # nothing unpacked yet
    for name, days in (("black-old", 3), ("black-new", 1)):
        folder = tmp_path / "trees" / name
        (folder / "src").mkdir(parents=True)
        os.utime(folder, (time.time() - days * 86400,) * 2)
    ws.prune()
    assert [p.name for p in (tmp_path / "trees").iterdir()] == ["black-new"]
