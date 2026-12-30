"""Run one pytest file against one source tree and report a single verdict.

pass / fail / invalid. "invalid" covers collection errors, skips, timeouts and mixed results.
Gate 1 only: these tests are our own, so this uses a network-less process, not the full sandbox.
"""
import os, pathlib, shutil, subprocess, sys, tempfile
import xml.etree.ElementTree as ET

ROOT = pathlib.Path(os.environ["GATE1_ROOT"])
SRC = {"pytest": "src", "black": "src", "sqlfluff": "src", "attrs": "src"}


def verdict(project, tree, test_file, repeats=1, timeout=120, show=False, extra=()):
    seen = set()
    for _ in range(repeats):
        with tempfile.TemporaryDirectory() as d:
            t = pathlib.Path(d) / "test_submission.py"
            shutil.copy(test_file, t)
            (pathlib.Path(d) / "pytest.ini").write_text("[pytest]\n")
            env = {
                "PATH": f"{ROOT}/env/{project}/bin:/usr/bin:/bin", "HOME": d, "TMPDIR": d, "MPLBACKEND": "Agg",
                "PYTHONPATH": str(pathlib.Path(tree) / SRC.get(project, "")), "PYTHONDONTWRITEBYTECODE": "1",
            }
            cmd = ["unshare", "-n", f"{ROOT}/env/{project}/bin/python", "-m", "pytest", "-q", "--tb=short",
                   "-p", "no:cacheprovider", "--junitxml", f"{d}/r.xml", str(t), *extra]
            try:
                p = subprocess.run(cmd, cwd=d, env=env, capture_output=True, text=True, timeout=timeout)
            except subprocess.TimeoutExpired:
                return "invalid"
            if show:
                print(p.stdout[-show:], p.stderr[-800:])
            try:
                s = ET.parse(f"{d}/r.xml").getroot().find("testsuite").attrib
            except Exception:
                return "invalid"
            n, bad, err, skip = (int(s[k]) for k in ("tests", "failures", "errors", "skipped"))
            seen.add("invalid" if n == 0 or err or skip else "fail" if bad else "pass")
    return seen.pop() if len(seen) == 1 else "invalid"


if __name__ == "__main__":
    print(verdict(sys.argv[1], sys.argv[2], sys.argv[3], show=3000))
