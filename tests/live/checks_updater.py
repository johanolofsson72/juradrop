"""Live checks: the auto-updater, against a local update server.

Needs two builds of the app with a config overlay (see README.md): the current
version and a higher one, both signed with a throwaway key and pointing at
http://127.0.0.1:18500/latest.json. The app installs onto a copy in the work folder.
"""

import json
import os
import shutil
import subprocess
import threading
import time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

from harness import APP, WORK, App, CheckFailed, Fake, make_file, outputs, wait_for

NEXT = Path(os.environ.get("JURADROP_LIVE_NEXT_APP", ""))  # folder with JuraDrop.app.tar.gz + .sig
PORT = 18500
ZONE = "Sammanfatta"


class UpdateServer:
    def __init__(self, version="0.6.1", signature=None, body=None, rate=None, minimum="14.0", cut=False, notes="Rättade fel i provversionen."):
        self.version, self.body, self.rate, self.notes, self.minimum, self.cut = version, body, rate, notes, minimum, cut
        self.signature = signature or (NEXT / "JuraDrop.app.tar.gz.sig").read_text()
        self.archive = (NEXT / "JuraDrop.app.tar.gz").read_bytes()
        self.requests = []
        outer = self

        class Handler(BaseHTTPRequestHandler):
            def do_GET(self):  # noqa: N802
                outer.requests.append(self.path)
                data = outer.archive if self.path.endswith(".tar.gz") else outer.manifest()
                self.send_response(200)
                self.send_header("Content-Length", str(len(data)))
                self.end_headers()
                try:
                    if self.path.endswith(".tar.gz") and outer.cut:
                        self.wfile.write(data[:len(data) // 3])
                        self.wfile.flush()
                        self.connection.shutdown(2)
                    elif self.path.endswith(".tar.gz") and outer.rate:
                        step = len(data) // 40 + 1
                        for start in range(0, len(data), step):
                            self.wfile.write(data[start:start + step])
                            time.sleep(outer.rate)
                    else:
                        self.wfile.write(data)
                except (BrokenPipeError, ConnectionResetError):
                    pass

            def log_message(self, *args):
                pass

        ThreadingHTTPServer.allow_reuse_address = True
        self.server = ThreadingHTTPServer(("127.0.0.1", PORT), Handler)
        self.server.daemon_threads = True

    def manifest(self):
        if self.body is not None:
            return self.body
        entry = {"signature": self.signature, "url": f"http://127.0.0.1:{PORT}/JuraDrop.app.tar.gz"}
        return json.dumps({
            "version": self.version, "notes": self.notes, "pub_date": "2026-12-26T00:00:00Z",
            "minimum_system_version": self.minimum,
            "platforms": {"darwin-aarch64": entry, "darwin-x86_64": entry},
        }).encode()

    def __enter__(self):
        threading.Thread(target=self.server.serve_forever, daemon=True).start()
        return self

    def __exit__(self, *_):
        self.server.shutdown()
        self.server.server_close()


def installed_copy():
    folder = WORK / f"installed-{time.time_ns()}"
    folder.mkdir()
    subprocess.run(["cp", "-R", str(APP), str(folder / "JuraDrop.app")], check=True)
    return folder / "JuraDrop.app"


def bundle_version(bundle):
    return subprocess.run(
        ["plutil", "-extract", "CFBundleShortVersionString", "raw", str(bundle / "Contents/Info.plist")],
        capture_output=True, text=True).stdout.strip()


def restarted_pid(bundle, old, timeout=20):
    def probe():
        found = subprocess.run(["pgrep", "-f", str(bundle / "Contents/MacOS/juradrop")],
                               capture_output=True, text=True).stdout.split()
        return next((int(p) for p in found if int(p) != old), None)
    return wait_for(probe, timeout, "the app to start again")


def to_ready(app):
    app.press("Uppdatering tillgänglig", timeout=20)
    app.press("Installera nu")
    app.see("Klar att installera — starta om?", 60)


def restart_button(app):
    """The panel opened for “Installera nu” is still open."""
    app.press("Starta om")


def sc110_sc111_sc112_sc155_update():
    bundle = installed_copy()
    before = bundle_version(bundle)
    with UpdateServer(rate=0.12) as server, Fake() as fake:
        app = App(fake.url, bundle=bundle).__enter__()
        app.ready()
        app.see("Uppdatering tillgänglig", 20)
        app.zone_says(ZONE, "Släpp .docx")  # non-modal: zones still usable
        app.press("Uppdatering tillgänglig")
        app.see(server.notes)
        app.press("Installera nu")
        app.see("Hämtar uppdatering…", 10)
        seen = set()
        while not app.sees("Klar att installera"):
            seen.update(t for t in app.texts() if t.startswith("Hämtar uppdatering… ") and t.endswith("%"))
            time.sleep(0.2)
        assert len(seen) >= 3, seen
        restart_button(app)
        new = restarted_pid(bundle, app.pid)
        app.proc.wait(10)
        app.pid = new
        app.ready()
        banner = [t for t in app.texts() if "misslyckades" in t or "Kunde inte installera" in t]
        after = bundle_version(bundle)
        os.kill(new, 15)
    assert after == server.version and before != after and not banner, (before, after, banner)
    shutil.rmtree(bundle.parent)
    counts = sorted(int(t.split()[-1].rstrip("%")) for t in seen)
    return {
        "SC-110": f"badge “Uppdatering tillgänglig”, zones usable, notes “{server.notes}”",
        "SC-111": f"“Hämtar uppdatering… N%” counted {counts[0]}–{counts[-1]} %",
        "SC-112": f"“Klar att installera — starta om?” then a new process running {after}",
        "SC-155": f"{before} replaced by {after}, app back with zones ready, no failure text",
    }


def sc113_wait_for_running_job():
    bundle = installed_copy()
    doc = make_file("avtal.txt", "Avtalet gäller i tolv månader.")
    with UpdateServer(), Fake(generate=[{"text": "KORT.", "delay": 14}]) as fake:
        app = App(fake.url, bundle=bundle).__enter__()
        app.ready()
        to_ready(app)
        app.drop(ZONE, doc)
        app.see("ARBETAR", 5)
        restart_button(app)
        app.see("Väntar tills jobben är klara…", 5)
        assert app.proc.poll() is None and not outputs(doc)
        cancel = "Avbryt" in app.texts()
        new = restarted_pid(bundle, app.pid, 40)
        finished = outputs(doc)
        app.proc.wait(10)
        os.kill(new, 15)
    assert finished and "KORT." in finished[0].read_text() and cancel, (finished, cancel)
    assert bundle_version(bundle) == "0.6.1"
    shutil.rmtree(bundle.parent)
    return {"SC-113": "“Väntar tills jobben är klara…” + Avbryt; result written first, then restart by itself"}


def failure_text(app, text):
    """Failures are silent (spec 007 FR-010): the reason is behind the footnote."""
    label = app_footnote(app)
    assert not app.sees(text) and not app.sees("Uppdatering tillgänglig")
    app.press(label)
    try:
        app.see(text, 5)
    except CheckFailed:
        raise CheckFailed(f"wanted “{text}”, footnote panel says {app.texts()[-8:]}") from None
    app.see("Sök efter uppdateringar igen")
    return text


def app_footnote(app):
    return wait_for(lambda: next((t for t in app.texts() if t.startswith("Senast sökt: ")), None),
                    30, "the “Senast sökt” footnote")


def sc114_bad_signature():
    old = (NEXT.parent / APP.parent.name / "JuraDrop.app.tar.gz.sig").read_text()  # valid key, other file
    bundle = installed_copy()
    with UpdateServer(signature=old) as server, Fake() as fake, App(fake.url, bundle=bundle) as app:
        app.ready().press("Uppdatering tillgänglig", timeout=20)
        app.press("Installera nu")
        text = failure_text(app, "Säkerhetskontrollen misslyckades — uppdateringen installeras inte")
        assert any(p.endswith(".tar.gz") for p in server.requests)
    assert bundle_version(bundle) != server.version
    shutil.rmtree(bundle.parent)
    return {"SC-114": f"signature of another file: “{text}”, bundle unchanged"}


def sc115_sc141_offline():
    with Fake() as fake, App(fake.url) as app:  # nothing listens on the update port
        app.ready()
        text = failure_text(app, "Kan inte nå GitHub — kontrollera nätverksanslutningen")
        app.zone_says(ZONE, "Släpp .docx")
        with UpdateServer():
            app.press("Sök efter uppdateringar igen")
            app.see("Uppdatering tillgänglig", 15)
    return {
        "SC-115": f"behind the footnote: “{text}”, zones usable, a new search finds the update once online",
        "SC-141": "check at launch fails silently: no badge, only “Senast sökt”. The 4-hour tick was not waited for",
    }


def sc116_bad_manifest():
    with UpdateServer(body=b"<html>404</html>"), Fake() as fake, App(fake.url) as app:
        text = failure_text(app.ready(), "Uppdateringsservern svarade med ogiltigt innehåll")
    return {"SC-116": f"HTML instead of JSON: “{text}”"}


def sc166_download_drops():
    bundle = installed_copy()
    with UpdateServer(cut=True) as server, Fake() as fake, App(fake.url, bundle=bundle) as app:
        app.ready().press("Uppdatering tillgänglig", timeout=20)
        app.press("Installera nu")
        text = failure_text(app, "Nedladdningen avbröts — försök igen")
        server.cut = False
        app.press("Sök efter uppdateringar igen")
        app.press("Installera nu", timeout=20)  # the badge's panel is still open
        app.see("Klar att installera — starta om?", 60)
    assert bundle_version(bundle) == bundle_version(APP)
    shutil.rmtree(bundle.parent)
    return {"SC-166": f"connection cut after a third: “{text}”, a new search then downloads it fully"}


def sc117_newer_macos_needed():
    with UpdateServer(minimum="99.0"), Fake() as fake, App(fake.url) as app:
        text = failure_text(app.ready(), "Den nya versionen kräver en nyare macOS — uppdatera macOS först")
    return {"SC-117": f"manifest asks for macOS 99.0: “{text}”, no badge"}


def sc156_manifest_moved():
    bundle = installed_copy()
    with UpdateServer() as server, Fake() as fake, App(fake.url, bundle=bundle) as app:
        app.ready()
        to_ready(app)
        server.version = "0.6.2"
        restart_button(app)
        text = failure_text(app, "Kunde inte installera uppdateringen")
        assert app.proc.poll() is None
    assert bundle_version(bundle) == bundle_version(APP)
    shutil.rmtree(bundle.parent)
    return {"SC-156": f"“{text}” behind the footnote, bundle unchanged, app still running"}


CHECKS = [
    (["SC-110", "SC-111", "SC-112", "SC-155"], sc110_sc111_sc112_sc155_update),
    (["SC-113"], sc113_wait_for_running_job),
    (["SC-114"], sc114_bad_signature),
    (["SC-115", "SC-141"], sc115_sc141_offline),
    (["SC-116"], sc116_bad_manifest),
    (["SC-166"], sc166_download_drops),
    (["SC-117"], sc117_newer_macos_needed),
    (["SC-156"], sc156_manifest_moved),
]
