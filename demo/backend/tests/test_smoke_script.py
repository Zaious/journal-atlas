"""The smoke test must notice a dead language model (BO-8). Runs the real script
against a small local server; its page checks fail here and are not looked at."""

from __future__ import annotations

import json
import shutil
import subprocess
import threading
import time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

import pytest

SCRIPT = Path(__file__).resolve().parents[2] / "frontend" / "scripts" / "smoke.mjs"
NODE = shutil.which("node")
KEY = "has a key for its language model"
PROBE = "named in the settings exist"
FAILED = "no visitor's search failed"


def stamp(hours_ago: float) -> str:
    return time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime(time.time() - hours_ago * 3600))


def failures(health: dict) -> set[str]:
    class Handler(BaseHTTPRequestHandler):
        def do_GET(self):
            body = json.dumps(health if self.path == "/api/health" else {}).encode()
            self.send_response(200)
            self.send_header("content-length", str(len(body)))
            self.end_headers()
            self.wfile.write(body)

        def do_POST(self):
            self.rfile.read(int(self.headers["content-length"]))
            self.send_response(422)
            self.send_header("content-length", "0")
            self.end_headers()

        def log_message(self, *_):
            pass

    server = ThreadingHTTPServer(("127.0.0.1", 0), Handler)
    threading.Thread(target=server.serve_forever, daemon=True).start()
    url = f"http://127.0.0.1:{server.server_port}"
    try:
        out = subprocess.run([NODE, str(SCRIPT), url, "--api", url], capture_output=True, text=True,
                             encoding="utf-8", timeout=60).stdout
    finally:
        server.shutdown()
        server.server_close()
    assert "smoke:" in out
    failed = [line for line in out.splitlines() if line.startswith("FAIL")]
    return {name for name in (KEY, PROBE, FAILED) if any(name in line for line in failed)}


@pytest.mark.skipif(NODE is None, reason="needs Node.js")
@pytest.mark.parametrize("ready,model,expected", [
    (True, {"probe": "ok", "last_success": None, "last_failure": None}, set()),
    (True, {"probe": "ok", "last_success": stamp(1), "last_failure": stamp(2)}, set()),
    (True, {"probe": "ok", "last_success": stamp(2), "last_failure": stamp(1)}, {FAILED}),
    (True, {"probe": "ok", "last_success": None, "last_failure": stamp(1)}, {FAILED}),
    (True, {"probe": "ok", "last_success": stamp(50), "last_failure": stamp(30)}, set()),
    (True, {"probe": "failing", "last_success": stamp(1), "last_failure": None}, {PROBE}),
    (True, {"probe": "unknown", "last_success": None, "last_failure": None}, set()),
    (False, {"probe": "unknown", "last_success": None, "last_failure": None}, {KEY}),
    (True, None, {PROBE, FAILED}),
])
def test_smoke_notices_a_dead_model(ready, model, expected):
    assert failures({"provider_ready": ready, **({"model": model} if model else {})}) == expected
