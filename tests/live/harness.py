"""Spec 049 — shared plumbing for the live scenario suite.

Starts the REAL debug JuraDrop.app with its own temporary home, so neither the
developer's JuraDrop data nor the installed app is touched, and reads what the
user would see through the accessibility tree.
"""

import json
import os
import signal
import subprocess
import sys
import tempfile
import time
import urllib.request
from pathlib import Path

HERE = Path(__file__).resolve().parent
REPO = HERE.parent.parent
WORK = Path(os.environ.get("JURADROP_LIVE_WORK") or tempfile.mkdtemp(prefix="juradrop-live-"))
APP = Path(
    os.environ.get("JURADROP_LIVE_APP")
    or REPO / "src-tauri/target/aarch64-apple-darwin/debug/bundle/macos/JuraDrop.app"
)
BUNDLE_ID = "se.noisycricket.juradrop"
SMART, SNABB, STOR = "gemma4:e4b-it-qat", "gemma4:e2b-it-qat", "gemma4:12b-it-qat"
RESULTS = WORK / f"results{os.environ.get('JURADROP_LIVE_TAG', '')}.json"


class CheckFailed(AssertionError):
    pass


def driver_path() -> Path:
    binary, source = WORK / "axdriver", HERE / "axdriver.swift"
    if not binary.exists() or binary.stat().st_mtime < source.stat().st_mtime:
        WORK.mkdir(parents=True, exist_ok=True)
        subprocess.run(["swiftc", "-swift-version", "5", "-O", str(source), "-o", str(binary)], check=True)
    return binary


def ax(*args) -> str:
    done = subprocess.run([str(driver_path()), *map(str, args)], capture_output=True, text=True)
    if done.returncode:
        raise CheckFailed(f"axdriver {args[0]}: {done.stderr.strip()}")
    return done.stdout


def wait_for(probe, timeout, what, every=0.15):
    deadline = time.time() + timeout
    while time.time() < deadline:
        value = probe()
        if value:
            return value
        time.sleep(every)
    raise CheckFailed(f"not seen within {timeout}s: {what}")


def record(sc, ok, evidence, simulated=""):
    data = json.loads(RESULTS.read_text()) if RESULTS.exists() else {}
    data[sc] = {"ok": ok, "evidence": evidence, "simulated": simulated, "at": time.strftime("%F %T")}
    RESULTS.write_text(json.dumps(data, ensure_ascii=False, indent=1))
    print(f"{'PASS' if ok else 'FAIL'}  {sc}  {evidence}", flush=True)


class Fake:
    """The fake engine, one process per check."""

    def __init__(self, **state):
        self.proc = subprocess.Popen(
            [sys.executable, str(HERE / "fake_ollama.py")], stdout=subprocess.PIPE, text=True
        )
        self.url = f"http://127.0.0.1:{self.proc.stdout.readline().split()[1]}"
        self.set(**{"models": [SMART], **state})

    def set(self, **state):
        request = urllib.request.Request(self.url + "/__set", json.dumps(state).encode(), method="POST")
        urllib.request.urlopen(request, timeout=5).read()

    def log(self, route=None):
        entries = json.loads(urllib.request.urlopen(self.url + "/__log", timeout=5).read())
        return [e for e in entries if route is None or e["route"] == route]

    def __enter__(self):
        return self

    def __exit__(self, *_):
        self.proc.kill()
        self.proc.wait()


def new_home(consent="fortsatt", root=None) -> Path:
    home = Path(tempfile.mkdtemp(prefix="home-", dir=root or WORK))
    data = app_data(home)
    data.mkdir(parents=True)
    if consent:
        (data / "consent.json").write_text(
            json.dumps({"schemaVersion": 1, "choice": consent, "askedAt": "2026-12-25T12:00:00Z"})
        )
    return home


def app_data(home: Path) -> Path:
    return home / "Library/Application Support" / BUNDLE_ID


class App:
    """One run of the real app. `engine=None` leaves the shipped 11434 address."""

    def __init__(self, engine=None, home=None, bundle=None, env=None):
        self.home = home or new_home()
        self.bundle = Path(bundle or APP)
        self.log_path = self.home / "app.log"
        self.env = {
            **{k: v for k, v in os.environ.items() if not k.startswith("JURADROP_")},
            "HOME": str(self.home),
            "CFFIXED_USER_HOME": str(self.home),
            "JURADROP_SUPPRESS_OPEN": "1",
            **({"JURADROP_OLLAMA_URL": engine} if engine else {}),
            **(env or {}),
        }
        self.pid = None

    def __enter__(self):
        self.log_file = open(self.log_path, "ab")
        self.proc = subprocess.Popen(
            [str(self.bundle / "Contents/MacOS/juradrop")],
            env=self.env, stdout=self.log_file, stderr=self.log_file, start_new_session=True,
        )
        self.pid = self.proc.pid
        wait_for(lambda: any(n["role"] == "AXWebArea" for n in self.nodes()), 30, "the JuraDrop window")
        return self

    def __exit__(self, *_):
        if self.proc.poll() is None:
            # SIGTERM skips RunEvent::Exit; Cmd+Q is what a user does.
            self.quit()

    def quit(self):
        subprocess.run(
            ["osascript", "-e",
             f'tell application "System Events" to tell (first process whose unix id is {self.pid}) '
             'to click menu item -1 of menu 1 of menu bar item 2 of menu bar 1'],
            capture_output=True,
        )
        try:
            self.proc.wait(8)
        except subprocess.TimeoutExpired:
            self.proc.send_signal(signal.SIGTERM)
            self.proc.wait(5)

    # ── reading ──────────────────────────────────────────────────────────
    def nodes(self):
        try:
            return [json.loads(line) for line in ax("dump", self.pid).splitlines()]
        except CheckFailed:
            return []

    def texts(self):
        return [n[k] for n in self.nodes() for k in ("value", "title", "label") if n[k]]

    def sees(self, text):
        return any(text in t for t in self.texts())

    def see(self, text, timeout=10):
        wait_for(lambda: self.sees(text), timeout, f"“{text}”")
        return text

    def gone(self, text, timeout=10):
        wait_for(lambda: not self.sees(text), timeout, f"“{text}” to disappear")

    def ready(self):
        self.see("Drop-zoner", 30)
        # The status card is hidden when ready; the idle prompt is the signal.
        self.zone_says("Sammanfatta", "Släpp .docx", 30)
        time.sleep(0.5)
        return self

    def log(self):
        return self.log_path.read_text(errors="replace")

    def zone(self, title):
        for node in self.nodes():
            if node["role"] == "AXGroup" and (node["label"] or node["title"]).startswith(f"{title} — "):
                return node
        raise CheckFailed(f"zone “{title}” not in the window")

    def zone_texts(self, title):
        z = self.zone(title)
        inside = lambda n: (  # noqa: E731
            z["x"] - 1 <= n["x"] and n["x"] + n["w"] <= z["x"] + z["w"] + 1
            and z["y"] - 1 <= n["y"] and n["y"] + n["h"] <= z["y"] + z["h"] + 1
        )
        return [
            n["value"] or n["title"] or n["label"] for n in self.nodes()
            if n["role"] in ("AXStaticText", "AXButton") and inside(n)
        ]

    def zone_says(self, title, text, timeout=10):
        try:
            wait_for(lambda: any(text in t for t in self.zone_texts(title)), timeout, f"“{text}” in zone {title}")
        except CheckFailed as error:
            raise CheckFailed(f"{error}; it says {self.zone_texts(title)}") from None
        return text

    # ── acting ───────────────────────────────────────────────────────────
    def press(self, label, nth=0, timeout=10):
        def attempt():
            try:
                ax("press", self.pid, label, nth)
                return True
            except CheckFailed as error:
                attempt.error = error
                return False
        attempt.error = None
        try:
            wait_for(attempt, timeout, f"pressable “{label}”")
        except CheckFailed as error:
            raise CheckFailed(f"{error}: {attempt.error}") from None

    def close_panel(self):
        """The slide-in panel comes last in the window, after the tip card's own “Stäng”."""
        buttons = [n for n in self.nodes() if n["role"] == "AXButton" and "Stäng" in (n["title"], n["label"])]
        self.press("Stäng", len(buttons) - 1)

    def key(self, code, cmd=False):
        ax("key", self.pid, code, *(["cmd"] if cmd else []))

    def activate(self):
        subprocess.run(
            ["osascript", "-e", 'tell application "System Events" to set frontmost of '
             f"(first process whose unix id is {self.pid}) to true"], check=True, capture_output=True,
        )
        time.sleep(0.5)

    def drop(self, title, *files, hold_ms=250, drops=1, gap_ms=0, wait=True):
        self.activate()
        z = self.zone(title)
        x, y = z["x"] + z["w"] / 2, z["y"] + z["h"] / 2
        command = [str(driver_path()), "drag", str(x), str(y), str(hold_ms), str(drops), str(gap_ms),
                   *map(str, files)]
        proc = subprocess.Popen(command)
        if wait:
            proc.wait(30)
        return proc


def outputs(source: Path):
    """Files JuraDrop wrote next to `source`."""
    return sorted(p for p in source.parent.iterdir() if p != source and p.name.startswith(source.stem + "."))


def wait_output(source: Path, timeout=30, count=1):
    wait_for(lambda: len(outputs(source)) >= count, timeout, f"{count} result file(s) next to {source.name}")
    return outputs(source)


def make_file(name, content) -> Path:
    folder = Path(tempfile.mkdtemp(prefix="docs-", dir=WORK))
    path = folder / name
    path.write_bytes(content if isinstance(content, bytes) else content.encode())
    return path
