"""What a validator offers to miners, over plain HTTP.

    GET  /tasks           changes that can be sealed or revealed now
    GET  /log?after=SEQ   the public log, in pages
    POST /seal            {"task", "seal"}
    POST /reveal          {"task", "claim", "salt"}

Only POST requests must be signed, by a hotkey registered on the subnet.
"""
import json
import sys
import threading
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import parse_qs, urlsplit

from ..tasks.store import Already, Refused

MAX_BODY, PAGE, MAX_CONNECTIONS, TIMEOUT = 200_000, 500, 64, 10


class Server(ThreadingHTTPServer):
    daemon_threads = True

    def __init__(self, address, open_store, who, registered):
        """`open_store()` gives a new Store, `who(headers, method, path, body)` checks the signature, `registered(hotkey)` asks the chain."""
        self.open_store, self.who, self.registered = open_store, who, registered
        self.free = threading.BoundedSemaphore(MAX_CONNECTIONS)
        super().__init__(address, Handler)

    def process_request(self, request, client_address):
        if not self.free.acquire(blocking=False):  # too busy; the miner tries again
            self.shutdown_request(request)
            return
        try:
            super().process_request(request, client_address)
        except BaseException:
            self.free.release()
            raise

    def process_request_thread(self, request, client_address):
        try:
            super().process_request_thread(request, client_address)
        finally:
            self.free.release()

    def handle_error(self, request, client_address):
        if not isinstance(sys.exception(), (ConnectionError, TimeoutError)):
            super().handle_error(request, client_address)


class Handler(BaseHTTPRequestHandler):
    timeout = TIMEOUT

    def log_message(self, *a):
        pass

    def answer(self, code, body):
        data = json.dumps(body).encode()
        self.send_response(code)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(data)))
        self.end_headers()
        self.wfile.write(data)

    def handled(self, work):
        try:
            code, body = work()
        except PermissionError as e:
            code, body = 401, {"error": str(e)}
        except Refused as e:
            code, body = 409, {"error": str(e)}
        except (ValueError, KeyError, TypeError, AttributeError, RecursionError):
            code, body = 400, {"error": "the request cannot be read"}
        except (ConnectionError, TimeoutError):
            raise
        except Exception as e:  # our fault, for example the chain cannot be reached
            print(f"{self.path}: {type(e).__name__}: {e}", file=sys.stderr, flush=True)
            code, body = 503, {"error": "try again later"}
        self.answer(code, body)

    def do_GET(self):
        self.handled(self.get)

    def do_POST(self):
        self.handled(self.post)

    def get(self):
        url, store = urlsplit(self.path), self.server.open_store()
        try:
            if url.path == "/tasks":
                now = store.now()
                return 200, {"now": now, "tasks": store.rows("SELECT * FROM tasks WHERE reveal_by>? ORDER BY opened, id", now)}
            if url.path == "/log":
                after = int(parse_qs(url.query).get("after", ["0"])[0])
                return 200, {"log": store.rows("SELECT * FROM log WHERE seq>? ORDER BY seq LIMIT ?", max(0, min(after, 2**62)), PAGE)}
        finally:
            store.db.close()
        return 404, {"error": "no such page"}

    def post(self):
        size = int(self.headers["Content-Length"])
        if not 0 <= size <= MAX_BODY:
            self.close_connection = True
            return 413, {"error": "the request is too large"}
        body = self.rfile.read(size)
        if self.path not in ("/seal", "/reveal"):
            return 404, {"error": "no such page"}
        hotkey = self.server.who(dict(self.headers), "POST", self.path, body)
        if not self.server.registered(hotkey):
            return 403, {"error": "this hotkey is not registered on the subnet"}
        b, store = json.loads(body), self.server.open_store()
        try:
            if self.path == "/seal":
                try:
                    store.seal(b["task"], hotkey, b["seal"])
                except Already:  # the miner missed our first answer
                    pass
                return 200, {"status": "sealed"}
            try:
                return 200, {"status": store.reveal(b["task"], hotkey, b["claim"], bytes.fromhex(b["salt"]))}
            except Already as e:
                return 200, {"status": e.status}
        finally:
            store.db.close()
