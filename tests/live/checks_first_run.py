"""Live checks: first-run wizard and the default model download."""

import json
import os
import subprocess
import time

from harness import SMART, WORK, App, Fake, app_data, new_home, wait_for

GB = 1_000_000_000
TOTAL = 6 * GB
SUCCESS = {"line": {"status": "success"}}


def progress(percent):
    return {"line": {"status": "pulling", "total": TOTAL, "completed": TOTAL * percent // 100}}


def file_progress(name, size, completed):
    return {"line": {"status": f"pulling {name}", "digest": f"sha256:{name}", "total": size, "completed": completed}}


def consent(home):
    path = app_data(home) / "consent.json"
    return json.loads(path.read_text())["choice"] if path.exists() else None


def pulls(fake):
    return len(fake.log("/api/pull"))


def percent(app):
    bars = [n["value"] for n in app.nodes() if n["role"] == "AXProgressIndicator"]
    return round(float(bars[0])) if bars else None


def sc040_sc041_sc046_sc131_happy_path():
    home = new_home(consent=None)
    # Gemma 4 is two files, 1 GB and 5.2 GB, and each one counts from zero.
    small, large = ("aa", 991_551_904), ("bb", 5_154_939_136)
    steps = [file_progress(*small, 10_000_000), {"gate": "a"}, file_progress(*small, small[1]), {"gate": "b"},
             file_progress(*large, 0), {"sleep": 1}, file_progress(*large, 1_590_000_000), {"gate": "c"}, SUCCESS]
    with Fake(models=[], pull=[steps]) as fake, App(fake.url, home) as app:
        app.see("Välkommen till JuraDrop", 30)
        app.see("lokalt på din dator")
        app.see("Dina dokument, instruktioner och resultat lämnar aldrig din dator.")
        app.see("från ollama.com")
        app.see("Efter det fungerar allt utan nät")
        assert consent(home) is None and pulls(fake) == 0, "acted before consent"
        app.press("Fortsätt")
        app.see("Hämtar AI-modell…")
        assert consent(home) == "fortsatt" and pulls(fake) == 1
        fake.set(open=["a"])
        wait_for(lambda: percent(app) == 16, 5, "16 % after the first of two files")
        fake.set(open=["a", "b"])
        shown = set()
        wait_for(lambda: shown.add(percent(app)) or 42 in shown, 8, "42 % on the bar")
        assert min(shown) == 16, f"the bar went backwards: {sorted(shown)}"
        size = next(t for t in app.texts() if " av " in t and "B" in t)
        app.see("Avbryt nedladdning")
        time.sleep(1.5)
        fake.set(open=["a", "b", "c"])
        finished = time.time()
        app.ready()
        app.gone("Hämtar AI-modell…")
        shown = time.time() - finished
    return {
        "SC-040": "welcome explains local-only; consent.json written only after Fortsätt",
        "SC-041": f"two files, one bar: 16 % then 42 %, “{size}”, “Avbryt nedladdning” shown",
        "SC-046": f"wizard gone and zones ready {shown:.1f} s after the last byte",
        "SC-131": "says the model is on the computer, nothing leaves it, and it works offline",
    }


def sc042_silence_shows_waiting():
    steps = [progress(10), {"sleep": 0.6}, progress(20), {"gate": "resume"}, progress(60), {"sleep": 1}, SUCCESS]
    with Fake(models=[], pull=[steps]) as fake, App(fake.url, new_home(consent=None)) as app:
        app.see("Välkommen till JuraDrop", 30)
        app.press("Fortsätt")
        wait_for(lambda: percent(app) == 20, 5, "20 %")
        app.see("Väntar på nätverk…", 9)
        time.sleep(2)
        assert percent(app) == 20, f"percent moved to {percent(app)}"
        fake.set(open=["resume"])
        app.see("Hämtar AI-modell…", 5)
        app.ready()
    return {"SC-042": "“Väntar på nätverk…” with the bar frozen at 20 %, then back to downloading"}


def sc044_stall_then_retry():
    stalled = [progress(5), {"hang": True}]
    with Fake(models=[], pull=[stalled, [progress(50), {"sleep": 1}, SUCCESS]]) as fake, \
            App(fake.url, new_home(consent=None)) as app:
        app.see("Välkommen till JuraDrop", 30)
        app.press("Fortsätt")
        started = time.time()
        app.see("Modellnedladdningen avbröts. Försök igen.", 110)
        waited = time.time() - started
        assert waited > 85, f"gave up after only {waited:.0f} s"
        app.press("Försök igen")
        app.ready()
    return {"SC-044": f"error after {waited:.0f} s of silence; Försök igen finished the download"}


def sc150_slow_download_survives():
    steps = [s for p in range(1, 12) for s in (progress(p * 9), {"sleep": 32})] + [SUCCESS]
    with Fake(models=[], pull=[steps]) as fake, App(fake.url, new_home(consent=None)) as app:
        app.see("Välkommen till JuraDrop", 30)
        app.press("Fortsätt")
        started = time.time()
        while time.time() - started < 345:
            assert not app.sees("avbröts"), f"killed after {time.time() - started:.0f} s"
            time.sleep(5)
        app.see("Drop-zoner", 40)
        took = time.time() - started
        assert pulls(fake) == 1
    return {"SC-150": f"one pull, {took:.0f} s with a line every 32 s, completed"}


def sc151_cancel_then_continue():
    slow = [progress(12), {"hang": True}]
    with Fake(models=[], pull=[slow, [progress(33), {"sleep": 2}, SUCCESS]]) as fake, \
            App(fake.url, new_home(consent=None)) as app:
        app.see("Välkommen till JuraDrop", 30)
        app.press("Fortsätt")
        app.see("Hämtar AI-modell…")
        app.press("Avbryt nedladdning")
        app.see("Välkommen till JuraDrop")
        app.press("Fortsätt")
        app.see("Hämtar AI-modell…", 2)
        wait_for(lambda: percent(app) == 33, 3, "33 % from the second pull")
        app.ready()
    return {"SC-151": "progress screen within 2 s of the second Fortsätt, at the new pull's 33 %"}


def sc152_error_then_cancel():
    failing = [progress(3), {"line": {"error": "connection reset by peer"}}]
    home = new_home(consent=None)
    with Fake(models=[], pull=[failing]) as fake, App(fake.url, home) as app:
        app.see("Välkommen till JuraDrop", 30)
        app.press("Fortsätt")
        app.see("Modellnedladdningen avbröts. Försök igen.")
        app.press("Avbryt")
        app.see("Välkommen till JuraDrop")
        assert pulls(fake) == 1 and consent(home) == "avbryt"
    return {"SC-152": "Avbryt on the error panel leads to the welcome screen, no new pull"}


def sc153_consent_not_saved():
    home = new_home(consent=None)
    folder = app_data(home)
    with Fake(models=[]) as fake, App(fake.url, home) as app:
        app.see("Välkommen till JuraDrop", 30)
        folder.chmod(0o500)
        try:
            app.press("Fortsätt")
            app.see("Kunde inte spara ditt val. Försök igen.")
            assert pulls(fake) == 0, "downloaded without saved consent"
        finally:
            folder.chmod(0o700)
        app.press("Fortsätt")
        app.ready()
    return {"SC-153": "read-only data folder: message shown, no download; works once writable"}


def sc154_model_already_there():
    home = new_home(consent=None)
    with Fake(models=[SMART]) as fake, App(fake.url, home) as app:
        app.see("Välkommen till JuraDrop", 30)
        app.press("Fortsätt")
        app.ready()
        assert pulls(fake) == 0 and consent(home) == "fortsatt"
    return {"SC-154": "Fortsätt opens the zones directly, no pull request"}


def sc047_later_launch():
    """The engine needs a few seconds; the welcome must not show meanwhile."""
    with Fake(tags_delay=4) as fake, App(fake.url) as app:
        started, seen = time.time(), set()
        while time.time() - started < 20 and "zones" not in seen:
            texts = app.texts()
            if any("Välkommen till JuraDrop" in t for t in texts):
                seen.add("welcome")
            if any("Startar AI" in t for t in texts):
                seen.add("starting")
            if any("Släpp .docx" in t for t in texts):
                seen.add("zones")
        fake.set(tags_delay=0)
        assert seen == {"starting", "zones"}, f"screens seen while starting: {sorted(seen)}"
        assert pulls(fake) == 0
    return {"SC-047": "4 s engine start: “Startar AI...” then zones, the welcome never shown"}


def sc045_disk_full():
    """Before the download (a really full disk) and in the middle of it."""
    image = WORK / "small.dmg"
    image.unlink(missing_ok=True)
    subprocess.run(["hdiutil", "create", "-size", "200m", "-fs", "APFS", "-volname", "jdsmall", str(image)],
                   check=True, capture_output=True)
    mount = WORK / "small"
    mount.mkdir(exist_ok=True)
    subprocess.run(["hdiutil", "attach", "-nobrowse", "-mountpoint", str(mount), str(image)],
                   check=True, capture_output=True)
    text = "Inte tillräckligt med diskutrymme. Frigör minst 8 GB."
    try:
        with Fake(models=[]) as fake, App(fake.url, new_home(consent=None, root=mount)) as app:
            app.see("Välkommen till JuraDrop", 30)
            app.press("Fortsätt")
            app.see(text)
            assert pulls(fake) == 0
    finally:
        time.sleep(1)
        subprocess.run(["hdiutil", "detach", "-force", str(mount)], capture_output=True)
        os.unlink(image)
    error = "write /Users/x/.ollama/models/blobs/sha256-ab-partial-0: no space left on device"
    failing = [progress(70), {"sleep": 1}, {"line": {"error": error}}]
    with Fake(models=[], pull=[failing]) as fake, App(fake.url, new_home(consent=None)) as app:
        app.see("Välkommen till JuraDrop", 30)
        app.press("Fortsätt")
        app.see("Försök igen")
        shown = [t for t in app.texts() if "diskutrymme" in t or "avbröts" in t]
    ok = any(text in t for t in shown)
    return {"SC-045": (ok, f"full before start: “{text}”. Full at 70 %: {sorted(set(shown))}")}


CHECKS = [
    (["SC-040", "SC-041", "SC-046", "SC-131"], sc040_sc041_sc046_sc131_happy_path),
    (["SC-042"], sc042_silence_shows_waiting),
    (["SC-044"], sc044_stall_then_retry),
    (["SC-150"], sc150_slow_download_survives),
    (["SC-151"], sc151_cancel_then_continue),
    (["SC-152"], sc152_error_then_cancel),
    (["SC-153"], sc153_consent_not_saved),
    (["SC-154"], sc154_model_already_there),
    (["SC-047"], sc047_later_launch),
    (["SC-045"], sc045_disk_full),
]
