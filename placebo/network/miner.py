"""The part of a miner that talks to validators. Finding mistakes is up to you: put claims in a folder, one JSON file each."""
import json
import urllib.error
import urllib.request

from ..checker.claim import BadClaim, check, seal
from ..tasks.store import new_salt

FAILED = "failed, will try again"


def call(url, method, path, body=b"", headers=None):
    """Returns (code, answer). Raises OSError when the validator cannot be reached or answers nonsense."""
    request = urllib.request.Request(url + path, data=body or None, method=method, headers=headers or {})
    try:
        with urllib.request.urlopen(request, timeout=30) as r:
            code, raw = r.status, r.read(10_000_000)
    except urllib.error.HTTPError as e:
        code, raw = e.code, e.read(10_000)
    try:
        return code, json.loads(raw)
    except ValueError:
        raise OSError(f"{url} gave no readable answer") from None


class Miner:
    def __init__(self, folder, hotkey, sign):
        """`sign(method, path, body, receiver)` returns headers. The folder also keeps salts and what each validator has received."""
        self.folder, self.hotkey, self.sign = folder, hotkey, sign
        self.file = folder / "sent.json.state"
        self.sent = json.loads(self.file.read_text()) if self.file.exists() else {}

    def salt(self, path):
        f = path.with_name(path.name + ".salt")
        if not f.exists():
            f.touch(mode=0o600)
            f.write_text(new_salt().hex())
        return bytes.fromhex(f.read_text())

    def step(self, validators):
        """Seal and reveal whatever is due, with each (hotkey, url). Returns [(file, validator, result)]."""
        news, claims = [], []
        for path in sorted(self.folder.glob("*.json")):
            try:
                claims.append((path, check(json.loads(path.read_text()))))
            except (BadClaim, ValueError) as e:
                news.append((path.name, "", f"skipped: {e}"))
        for validator, url in validators:
            try:
                code, answer = call(url, "GET", "/tasks")
                tasks, now = {t["id"]: t for t in answer["tasks"]}, answer["now"]
            except (OSError, KeyError, TypeError) as e:
                news.append(("", validator, f"cannot be reached: {e}"))
                continue
            for path, claim in claims:
                task, key = f"{claim['tool']}:{claim['change']}", f"{validator} {path.name}"
                t, had = tasks.get(task), self.sent.get(key)
                if t and not had and now < t["closes"]:
                    what, body = "/seal", {"task": task, "seal": seal(claim, self.hotkey, self.salt(path))}
                elif t and had == "sealed" and now >= t["closes"]:
                    what, body = "/reveal", {"task": task, "claim": claim, "salt": self.salt(path).hex()}
                else:
                    continue
                result = self.send(validator, url, what, body)
                news.append((path.name, validator, result))
                if not result.startswith(FAILED):
                    self.sent[key] = result.split(":")[0]
                    self.save()
        return news

    def send(self, validator, url, path, body):
        raw = json.dumps(body).encode()
        try:
            code, answer = call(url, "POST", path, raw, self.sign("POST", path, raw, validator))
        except OSError as e:
            return f"{FAILED}: {e}"
        if code == 200:
            return str(answer.get("status"))
        # Only 409 is about the claim itself. Anything else can pass later, for example once the hotkey is registered.
        return f"{'refused' if code == 409 else FAILED}: {answer.get('error')}"

    def save(self):
        new = self.file.with_suffix(".new")
        new.write_text(json.dumps(self.sent, indent=1))
        new.replace(self.file)
