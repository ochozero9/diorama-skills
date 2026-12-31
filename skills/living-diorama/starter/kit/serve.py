import http.server
import json
import os
import re
import socket
import sys
import urllib.request
from pathlib import Path
from urllib.parse import parse_qs, urlparse

HOME = Path(__file__).resolve().parents[1]
SITE = HOME / "site"
FIRST = int(os.environ.get("PORT", 5410))
HERE = "127.0.0.1"
MOST = 40_000_000
ENDINGS = {"film-sheet": ".png", "film-sound": ".wav"}


class Page(http.server.SimpleHTTPRequestHandler):
    extensions_map = {**http.server.SimpleHTTPRequestHandler.extensions_map, ".js": "text/javascript", ".json": "application/json", ".webp": "image/webp"}
    done = None

    def __init__(self, *args):
        super().__init__(*args, directory=str(SITE))

    def do_GET(self):
        if urlparse(self.path).path == "/which" and self.client_address[0] == HERE:
            self.answer(200, str(HOME))
            return
        super().do_GET()

    def do_POST(self):
        size = int(self.headers.get("Content-Length", 0))
        origin = self.headers.get("Origin", "")
        local = self.client_address[0] == HERE and origin in ("", f"http://{self.headers.get('Host')}")
        if not local or size > MOST:
            self.answer(403, "no")
            return
        body = self.rfile.read(size)
        where = urlparse(self.path)
        asked = {k: v[0] for k, v in parse_qs(where.query).items()}
        if where.path == "/save":
            self.answer(*keep(asked.get("scene", ""), asked.get("name", ""), body))
        elif where.path == "/done":
            self.answer(200, "ok")
            if self.done:
                self.done(json.loads(body))
        else:
            self.answer(404, "no")

    def answer(self, status, text):
        data = text.encode()
        self.send_response(status)
        self.send_header("Content-Type", "text/plain")
        self.send_header("Content-Length", str(len(data)))
        self.end_headers()
        self.wfile.write(data)

    def end_headers(self):
        self.send_header("Cache-Control", "no-store")
        super().end_headers()

    def log_message(self, *args):
        return


def keep(scene, name, body):
    if not re.fullmatch(r"[a-z][a-z0-9-]*", scene) or not re.fullmatch(r"still|visitor|focus-\d|lean-left|lean-right|film-\d{4}|film-sheet|film-sound", name):
        return 400, "no"
    if not (HOME / "scenes" / scene / "scene.py").exists():
        return 404, "no"
    if name == "still":
        (SITE / scene / "still.webp").write_bytes(body)
        return 200, "ok"
    kind = "film" if name.startswith("film") else "see"
    folder = HOME / "scenes" / scene / "build" / kind
    folder.mkdir(parents=True, exist_ok=True)
    (folder / f"{name}{ENDINGS.get(name, '.png' if kind == 'see' else '.jpg')}").write_bytes(body)
    return 200, "ok"


def own_address():
    with socket.socket(socket.AF_INET, socket.SOCK_DGRAM) as s:
        s.connect(("192.0.2.1", 9))
        return s.getsockname()[0]


def ours(port):
    try:
        with urllib.request.urlopen(f"http://{HERE}:{port}/which", timeout=1) as reply:
            return reply.read().decode() == str(HOME)
    except OSError:
        return False


def opened(host, handler=Page):
    for port in range(FIRST, FIRST + 10):
        try:
            return http.server.ThreadingHTTPServer((host, port), handler)
        except PermissionError:
            raise SystemExit("This program may not open a page on this computer. An agent that runs in a closed box needs permission for local network use.")
        except OSError:
            if ours(port) and handler is Page:
                raise SystemExit(f"It is already running: http://localhost:{port}/")
    raise SystemExit(f"The ports {FIRST} to {FIRST + 9} are all in use. Choose another: PORT=6200 ./diorama serve")


def serve(phone):
    server = opened("" if phone else HERE)
    port = server.server_address[1]
    print(f"The scene:        http://localhost:{port}/")
    print(f"The framing page: http://localhost:{port}/frame.html")
    if phone:
        print(f"On a phone in the same Wi-Fi: http://{own_address()}:{port}/")
    print("It runs until you stop it with Control-C.", flush=True)
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        print()


if __name__ == "__main__":
    serve("--phone" in sys.argv)
