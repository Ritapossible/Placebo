"""Run a case on one tree: result = run_case(project, tree, case)."""
import json, os, pathlib, subprocess, tempfile
ROOT = pathlib.Path(os.environ["GATE1_ROOT"]); H = pathlib.Path(__file__).parent
SRC = {"black": "src", "sqlfluff": "src"}


def run_case(project, tree, case, timeout=60):
    with tempfile.TemporaryDirectory() as t:
        env = {"PATH": "/usr/bin:/bin", "HOME": t, "PYTHONDONTWRITEBYTECODE": "1", "PYTHONPATH": str(pathlib.Path(tree) / SRC.get(project, ""))}
        try:
            r = subprocess.run(["unshare", "-n", f"{ROOT}/env/{project}/bin/python", str(H / "runcase.py"), project], input=json.dumps(case), text=True, capture_output=True, cwd=t, env=env, timeout=timeout)
            return json.loads(r.stdout.split("\x1e")[-1])
        except subprocess.TimeoutExpired:
            return {"error": "timeout"}
