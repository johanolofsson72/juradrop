"""Live checks: the startup card, saved settings and later launches."""

import os
import sqlite3
import time
from pathlib import Path

from harness import SNABB, SMART, App, Fake, app_data, new_home

TIP = "TIPS"
NEWS = "NYTT I VERSION"
# A real older build, for a real upgrade. native-smoke leaves one behind.
OLD_APP = os.environ.get("JURADROP_LIVE_OLD_APP")


def card(app):
    """(“tip” | “news” | None, the card's text)."""
    texts = [n["value"] for n in app.nodes() if n["role"] == "AXStaticText"]
    for kind, heading in (("tip", TIP), ("news", NEWS)):
        for index, text in enumerate(texts):
            if text.upper().startswith(heading) and len(text) < 30:
                return kind, texts[index + 1]
    return None, ""


def launch(fake, home, bundle=None):
    app = App(fake.url, home, bundle)
    app.__enter__()
    app.ready()
    time.sleep(1.2)  # WebKit writes localStorage to disk a moment later
    return app


def seen_once(fake):
    """A home whose “Nytt i version” has already been shown."""
    home = new_home()
    launch(fake, home).quit()
    return home


def sc157_to_sc160_tips():
    with Fake() as fake:
        home = seen_once(fake)
        app = launch(fake, home)
        kind, first = card(app)
        assert kind == "tip", (kind, first)
        app.quit()
        app = launch(fake, home)
        kind, second = card(app)
        assert kind == "tip" and second != first
        app.press("Nästa tips")
        time.sleep(0.4)
        third = card(app)[1]
        assert third not in (first, second)
        time.sleep(1)
        app.quit()
        app = launch(fake, home)
        fourth = card(app)[1]
        assert fourth not in (first, second, third), "Nästa tips was not remembered"
        shown = [fourth]
        for _ in range(17):
            app.press("Nästa tips")
            time.sleep(0.25)
            shown.append(card(app)[1])
        assert len(set(shown[:17])) == 17 and shown[17] == shown[0], f"{len(set(shown))} different tips"
        app.press("Stäng", 0)
        time.sleep(0.4)
        hidden = card(app)[0]
        time.sleep(1)
        app.quit()
        app = launch(fake, home)
        back = card(app)[0]
        app.quit()
    assert hidden is None and back == "tip"
    return {
        "SC-157": f"one tip above the zones: “{first[:60]}…”",
        "SC-158": "next launch shows the next tip; 17 different tips before the first repeats",
        "SC-159": "Nästa tips changes the tip and the next launch continues after it",
        "SC-160": "× hides the card, next launch shows a tip again",
    }


def sc161_tips_off():
    with Fake() as fake:
        home = seen_once(fake)
        app = launch(fake, home)
        app.press("Inställningar")
        app.press("Visa tips vid start Ett kort tips om appen varje gång du öppnar den.")
        time.sleep(1.5)
        app.quit()
        kinds = []
        for _ in range(2):
            app = launch(fake, home)
            kinds.append(card(app)[0])
            app.quit()
    assert kinds == [None, None], kinds
    return {"SC-161": "switched off in settings: no card on the next two launches"}


def sc162_real_upgrade():
    assert OLD_APP, "set JURADROP_LIVE_OLD_APP to a bundle older than the one under test"
    with Fake() as fake:
        home = new_home()
        launch(fake, home, OLD_APP).quit()
        app = launch(fake, home, OLD_APP)
        assert card(app)[0] == "tip"
        app.quit()
        app = launch(fake, home)
        kind, text = card(app)
        heading = next(t for t in app.texts() if t.upper().startswith(NEWS))
        app.press("Okej")
        time.sleep(1)
        app.quit()
        app = launch(fake, home)
        after = card(app)[0]
        app.quit()
    assert kind == "news" and after == "tip", (kind, after)
    return {"SC-162": f"old build then new build in the same home: “{heading}: {text[:50]}…” once, then a tip"}


def sc163_fresh_install():
    with Fake(models=[]) as fake, App(fake.url, new_home(consent=None)) as app:
        app.see("Välkommen till JuraDrop", 30)
        app.press("Fortsätt")
        app.ready()
        kind, text = card(app)
    assert kind == "tip", (kind, text)
    return {"SC-163": f"first card after the wizard is a tip: “{text[:50]}…”"}


def sc164_corrupt_storage():
    with Fake() as fake:
        home = seen_once(fake)
        stores = list(Path(home / "Library/WebKit").rglob("localstorage.sqlite3"))
        assert stores, "no localStorage file found"
        changed = 0
        for store in stores:
            with sqlite3.connect(store) as db:
                changed += db.execute(
                    "UPDATE ItemTable SET value = ? WHERE key = 'juradrop-startup'",
                    ("{inte json".encode("utf-16-le"),)).rowcount
        assert changed == 1, f"{changed} rows changed"
        app = launch(fake, home)
        kind = card(app)[0]
        app.press("Inställningar")
        box = next(n for n in app.nodes() if n["role"] == "AXCheckBox" and n["title"].startswith("Visa tips"))
        app.quit()
    assert kind and box["value"] == "1"
    return {"SC-164": f"broken JSON in localStorage: app starts, card shown ({kind}), tips setting on"}


def sc086_corrupt_settings():
    home = new_home()
    path = app_data(home) / "settings.json"
    path.write_text('{"schema_version": 1, "model_tier": "Sna')
    with Fake(models=[SMART, SNABB]) as fake, App(fake.url, home) as app:
        app.ready().press("Inställningar")
        time.sleep(1)
        radios = {n["label"] or n["title"]: n["value"] for n in app.nodes() if n["role"] == "AXRadioButton"}
        leaked = [t for t in app.texts() if "json" in t.lower() or "panick" in t.lower()]
        app.press("Snabb")
        time.sleep(0.5)
        saved = path.read_text()
    assert radios.get("Smart") == "1" and not leaked and "Snabb" in saved, (radios, leaked, saved)
    return {"SC-086": "half a settings.json: starts on Smart, nothing technical shown, next choice saves"}


CHECKS = [
    (["SC-157", "SC-158", "SC-159", "SC-160"], sc157_to_sc160_tips),
    (["SC-161"], sc161_tips_off),
    (["SC-162"], sc162_real_upgrade),
    (["SC-163"], sc163_fresh_install),
    (["SC-164"], sc164_corrupt_storage),
    (["SC-086"], sc086_corrupt_settings),
]
