#!/usr/bin/env python3
"""Spec 049 — a fake Ollama whose faults are switched on over a control route.

Only the engine is fake; the app under test is the real JuraDrop.app.

  GET  /api/tags      models listed in state["models"]
                      (after state["tags_delay"] s, or state["tags_status"] if not 200)
  POST /api/generate  state["generate"]: list of steps, the last one repeats
                      {"text": str, "delay": s, "done_reason": str} | {"status": 500} | {"drop": true}
  POST /api/pull      state["pull"]: list of steps, one list per call, last repeats
                      {"line": {...}} | {"sleep": s} | {"drop": true} | {"hang": true}
                      {"gate": name} waits until the name is in state["open"]
  POST /__set         merge JSON into the state
  GET  /__log         every request the app made
"""

import json
import sys
import threading
import time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

state = {
    "models": [],
    "generate": [{"text": "SVAR."}],
    "pull": [[{"line": {"status": "success"}}]],
    "open": [],
    "tags_status": 200,
    "tags_delay": 0,
}
log = []
lock = threading.Lock()
calls = {"generate": 0, "pull": 0}


class Handler(BaseHTTPRequestHandler):
    protocol_version = "HTTP/1.1"

    def reply(self, payload, status=200):
        body = json.dumps(payload).encode()
        self.send_response(status)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def body(self):
        return json.loads(self.rfile.read(int(self.headers.get("Content-Length", "0"))) or b"{}")

    def record(self, route, body=None):
        with lock:
            log.append({"t": time.time(), "route": route, "body": body})

    def abort(self):
        self.close_connection = True
        self.connection.close()

    def do_GET(self):  # noqa: N802
        if self.path == "/__log":
            with lock:
                return self.reply(log)
        self.record(self.path)
        time.sleep(state["tags_delay"])
        if self.path == "/api/tags" and state["tags_status"] == 200:
            return self.reply({"models": [{"name": name} for name in state["models"]]})
        return self.reply({"error": "unavailable"}, 503)

    def do_POST(self):  # noqa: N802
        body = self.body()
        if self.path == "/__set":
            with lock:
                state.update(body)
                for key in calls:
                    if key in body:
                        calls[key] = 0
            return self.reply({"ok": True})
        self.record(self.path, body)
        if self.path == "/api/generate":
            return self.generate(body)
        if self.path == "/api/pull":
            return self.pull(body)
        return self.reply({"error": "unmocked route"}, 404)

    def step(self, kind):
        with lock:
            index = min(calls[kind], len(state[kind]) - 1)
            calls[kind] += 1
            return state[kind][index]

    def generate(self, body):
        step = self.step("generate")
        time.sleep(step.get("delay", 0))
        try:
            if step.get("drop"):
                return self.abort()
            if "status" in step:
                return self.reply({"error": "model runner has unexpectedly stopped"}, step["status"])
            return self.reply({"model": body.get("model"), "response": step["text"], "done": True,
                               "done_reason": step.get("done_reason", "stop")})
        except (BrokenPipeError, ConnectionResetError):
            return None  # the app cancelled

    def pull(self, body):
        steps = self.step("pull")
        self.send_response(200)
        self.send_header("Content-Type", "application/x-ndjson")
        self.send_header("Connection", "close")
        self.end_headers()
        self.close_connection = True
        try:
            for step in steps:
                if "sleep" in step:
                    time.sleep(step["sleep"])
                elif "gate" in step:
                    while step["gate"] not in state["open"]:
                        time.sleep(0.05)
                elif step.get("hang"):
                    time.sleep(600)
                elif step.get("drop"):
                    return self.abort()
                else:
                    if step["line"].get("status") == "success":
                        with lock:
                            state["models"] = state["models"] + [body["name"]]
                    self.wfile.write(json.dumps(step["line"]).encode() + b"\n")
                    self.wfile.flush()
        except (BrokenPipeError, ConnectionResetError):
            self.record("/pull-disconnected", {"name": body.get("name")})

    def log_message(self, *args):
        pass


if __name__ == "__main__":
    server = ThreadingHTTPServer(("127.0.0.1", int(sys.argv[1]) if len(sys.argv) > 1 else 0), Handler)
    server.daemon_threads = True
    print(f"PORT {server.server_address[1]}", flush=True)
    server.serve_forever()
