"""Live checks of the bundled engine's life cycle.

The app only starts its own engine when its port is free. JURADROP_LIVE_PORT names
the port the app under test uses: 11434 as shipped, or another one in a throwaway
build from a copy of the source, which leaves an Ollama on this Mac alone.
JURADROP_LIVE_MODELS is a model folder that holds the Smart model.
"""

import os
import shutil
import signal
import socket
import subprocess
import time
import urllib.request

from harness import APP, WORK, App, CheckFailed, Fake, make_file, new_home, outputs, wait_for, wait_output

ZONE = "Sammanfatta"
MODELS = os.environ.get("JURADROP_LIVE_MODELS", "")
PORT = int(os.environ.get("JURADROP_LIVE_PORT", "11434"))
ENV = {"OLLAMA_MODELS": MODELS, "OLLAMA_NOPRUNE": "1"}
BINARIES = str(APP.resolve() / "Contents/MacOS")
TEXT = "Hyresvärden sade upp avtalet den 3 mars på grund av obetalda hyror. Hyresgästen bestrider uppsägningen."


def port_free():
    with socket.socket() as probe:
        return probe.connect_ex(("127.0.0.1", PORT)) != 0


def require_free_port():
    if not port_free():
        raise CheckFailed(f"port {PORT} is in use")


def children(pid):
    found = subprocess.run(["pgrep", "-P", str(pid), "ollama"], capture_output=True, text=True).stdout.split()
    return [int(p) for p in found]


def sweep():
    """A killed engine leaves its model runner behind; only ours is matched."""
    subprocess.run(["pkill", "-9", "-f", f"{BINARIES}/lib"], capture_output=True)


def crash(app):
    pid = wait_for(lambda: children(app.pid), 10, "the bundled engine")[0]
    os.kill(pid, signal.SIGKILL)
    sweep()
    return pid


def watch(app, seconds, until=None):
    """Everything the window said, in order, without repeats."""
    seen, end = [], time.time() + seconds
    while time.time() < end:
        texts = " | ".join(app.texts())
        for words in ("Startar AI", "AI-motorn svarar inte", "Släpp .docx", "Välkommen", "AI-motorn svarade inte"):
            if words in texts and words not in seen:
                seen.append(words)
        if until and until in seen:
            break
        time.sleep(0.05)
    return seen


def sc123_sc124_sc125_crashes():
    require_free_port()
    doc = make_file("dom.txt", TEXT * 40)
    with App(home=new_home(), env=ENV) as app:
        app.ready()
        app.drop(ZONE, doc)
        app.see("ARBETAR", 5)
        time.sleep(2)
        first = crash(app)
        started = time.time()
        app.zone_says(ZONE, "AI-motorn svarade inte — försök igen", 15)
        job = f"job in flight says so after {time.time() - started:.1f} s"
        second = wait_for(lambda: [p for p in children(app.pid) if p != first], 15, "a new engine process")[0]
        app.zone_says(ZONE, "Släpp .docx", 20)
        back = time.time() - started
        assert not outputs(doc), "half a result was written"
        app.drop(ZONE, doc)
        wait_output(doc, 240)
        app.zone_says(ZONE, "Släpp .docx", 20)
        crash(app)
        said = watch(app, 12, "AI-motorn svarar inte")
        final = [t for t in app.texts() if "AI-motorn" in t]
        time.sleep(11)
        assert not children(app.pid), "a third engine was started"
        ready_claims = app.sees("Släpp .docx")
        print(app.log()[-600:])
    sweep()
    return {
        "SC-123R": f"engine killed: new process {second}, zones ready {back:.1f} s later",
        "SC-125R": f"{job}; the same file dropped again gives a result",
        "SC-124R": (bool(final) and not ready_claims, f"second kill: window said {said}; now {final}"),
    }


def sc120_own_ollama_reused():
    require_free_port()
    env = {**os.environ, **ENV, "HOME": str(new_home()), "OLLAMA_HOST": f"127.0.0.1:{PORT}"}
    own = subprocess.Popen([f"{BINARIES}/ollama", "serve"], env=env,
                           stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    try:
        wait_for(lambda: not port_free(), 15, "the user's own engine")
        doc = make_file("dom.txt", TEXT)
        with App() as app:
            app.ready()
            assert not children(app.pid), "a second engine was started"
            app.drop(ZONE, doc)
            wait_output(doc, 240)
        assert own.poll() is None, "JuraDrop stopped the user's engine"
        assert urllib.request.urlopen(f"http://127.0.0.1:{PORT}/api/tags", timeout=5).status == 200
    finally:
        own.terminate()
        own.wait(10)
        sweep()
    return {"SC-120R": "no second engine started, a document was processed, the user's engine still runs after quit"}


def sc121_cannot_start():
    require_free_port()
    shown = {}
    # Another program holds the port, but it is not an Ollama.
    blocker = socket.create_server(("127.0.0.1", PORT))
    try:
        for who, consent in (("returning user", "fortsatt"), ("new user", None)):
            with App(home=new_home(consent=consent)) as app:
                shown[f"port taken, {who}"] = failure(app)
    finally:
        blocker.close()
    broken = WORK / f"broken-{time.time_ns()}"
    broken.mkdir()
    subprocess.run(["cp", "-R", str(APP), str(broken / "JuraDrop.app")], check=True)
    (broken / "JuraDrop.app/Contents/MacOS/ollama").unlink()
    with App(bundle=broken / "JuraDrop.app") as app:
        shown["engine file missing"] = failure(app)
    shutil.rmtree(broken)
    ok = all(texts for texts in shown.values())
    return {"SC-121R": (ok, "; ".join(f"{k}: {v}" for k, v in shown.items()))}


def failure(app):
    time.sleep(6)
    assert not app.sees("Släpp .docx"), "a zone claims to be ready"
    words = ("AI-motorn", "porten", "Porten", "starta", "oväntat")
    return sorted({t for t in app.texts() if any(w in t for w in words) and "tips" not in t.lower()})


def sc122_header_and_zones_agree():
    require_free_port()
    with App(home=new_home(), env=ENV) as app:
        wrong, end, states = [], time.time() + 25, set()
        while time.time() < end:
            texts = app.texts()
            starting = any("Startar AI" in t for t in texts)
            ready = any("Släpp .docx" in t for t in texts)
            states.add("starting" if starting else "ready" if ready else "other")
            if starting and ready:
                wrong.append(texts)
            if ready:
                break
        app.ready()
        assert urllib.request.urlopen(f"http://127.0.0.1:{PORT}/api/tags", timeout=5).status == 200
    assert not wrong and "ready" in states, (states, wrong[:1])
    return {"SC-122R": f"bundled engine started from cold: {sorted(states)}, never ready and starting at once"}


CHECKS = [
    (["SC-122R"], sc122_header_and_zones_agree),
    (["SC-123R", "SC-124R", "SC-125R"], sc123_sc124_sc125_crashes),
    (["SC-120R"], sc120_own_ollama_reused),
    (["SC-121R"], sc121_cannot_start),
]
