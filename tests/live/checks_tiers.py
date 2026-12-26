"""Live checks: downloading another model tier from the settings panel."""

import time

from harness import SMART, SNABB, STOR, App, Fake, wait_for

GB = 1_000_000_000
TOTAL = 4 * GB
SUCCESS = {"line": {"status": "success"}}
NETWORK = "Nedladdningen avbröts — kolla din uppkoppling."
DISK = "Det finns inte plats på disken för modellen."
# Measured: the bundled Ollama 0.40.26 with no way out to the network.
OFFLINE = ('pull model manifest: Get "https://registry.ollama.ai/v2/library/gemma4/manifests/e2b-it-qat": '
           "proxyconnect tcp: dial tcp 127.0.0.1:9: connect: connection refused")


def progress(percent):
    return {"line": {"status": "pulling", "total": TOTAL, "completed": TOTAL * percent // 100}}


def pulled(fake):
    return [e["body"]["name"] for e in fake.log("/api/pull")]


def open_settings(app):
    app.press("Inställningar")
    app.see("Snabbast och minst.")
    time.sleep(0.6)
    return app


def row(app, tier):
    """Texts and controls between this tier's label and the next one's."""
    nodes = app.nodes()
    group = next(n for n in nodes if n["role"] == "AXGroup" and n["value"].startswith(tier + " ")
                 or n["role"] == "AXGroup" and n["title"].startswith(tier + " "))
    inside = [n for n in nodes if group["y"] <= n["y"] < group["y"] + group["h"] and n["x"] >= group["x"]]
    return {
        "text": " | ".join(n["value"] for n in inside if n["role"] == "AXStaticText"),
        "buttons": {n["title"]: n["enabled"] for n in inside if n["role"] == "AXButton"},
        "radio": any(n["role"] == "AXRadioButton" for n in inside),
    }


def sc090_sc091_sc092_sc097_sc098_sc146_sc147_download():
    steps = [progress(1), {"gate": "a"}, progress(50), {"gate": "b"}, SUCCESS]
    with Fake(pull=[steps]) as fake, App(fake.url) as app:
        open_settings(app.ready())
        idle = row(app, "Snabb")
        assert "Inte nedladdad — ~4.3 GB" in idle["text"] and idle["buttons"].get("Ladda ned"), idle
        app.press("Ladda ned", 0)
        wait_for(lambda: "Avbryt" in row(app, "Snabb")["buttons"], 5, "Avbryt in the Snabb row")
        fake.set(open=["a"])
        wait_for(lambda: "50 %" in row(app, "Snabb")["text"], 5, "50 % in the Snabb row")
        text = row(app, "Snabb")["text"]
        other = row(app, "Stor")["buttons"]
        assert other.get("Ladda ned") is False, f"Stor can be started too: {other}"
        app.close_panel()
        app.gone("Inte nedladdad")
        time.sleep(1)
        open_settings(app)
        reopened = row(app, "Snabb")["text"]
        assert "50 %" in reopened, f"progress lost: {reopened}"
        assert pulled(fake) == [SNABB], pulled(fake)
        fake.set(open=["a", "b"])
        wait_for(lambda: row(app, "Snabb")["radio"], 10, "Snabb to become selectable")
    return {
        "SC-090": "“Inte nedladdad — ~4.3 GB” + Ladda ned starts one /api/pull",
        "SC-091": f"row shows “{text.split(' | ')[-1]}”",
        "SC-092": "row turned into a radio button by itself",
        "SC-097": "closed and reopened at 50 %: still 50 %, still one pull",
        "SC-098": "Ladda ned for Stor is disabled while Snabb downloads",
        "SC-146": "the downloading row offers only Avbryt, so a second start is impossible; one pull seen",
        "SC-147": "the other tier cannot start until the first is done",
    }


def failing(error=None, drop=False):
    last = {"drop": True} if drop else {"line": {"error": error}}
    return [progress(30), {"sleep": 0.5}, last]


def error_row(steps, expected, timeout=10):
    """Fail once, check the row's message, then retry to success."""
    with Fake(pull=[steps, [progress(80), {"sleep": 0.5}, SUCCESS]]) as fake, App(fake.url) as app:
        open_settings(app.ready())
        app.press("Ladda ned", 0)
        started = time.time()
        wait_for(lambda: "Försök igen" in row(app, "Snabb")["buttons"], timeout, "Försök igen")
        waited, text = time.time() - started, row(app, "Snabb")["text"].split(" | ")[-1]
        app.press("Försök igen")
        wait_for(lambda: row(app, "Snabb")["radio"], 10, "Snabb after the retry")
    return expected in text, f"“{text}” after {waited:.0f} s; Försök igen finished it"


def sc093_connection_lost():
    return {"SC-093": error_row(failing(drop=True), NETWORK)}


def sc094_stall():
    return {"SC-094": error_row([progress(30), {"hang": True}], NETWORK, 110)}


def sc095_disk_full():
    return {"SC-095": error_row(failing("write blobs/sha256-ab: no space left on device"), DISK)}


def sc142_offline():
    return {"SC-142": error_row([{"line": {"error": OFFLINE}}], NETWORK)}


def sc096_cancel():
    with Fake(pull=[[progress(30), {"hang": True}]]) as fake, App(fake.url) as app:
        open_settings(app.ready())
        app.press("Ladda ned", 0)
        wait_for(lambda: "30 %" in row(app, "Snabb")["text"], 5, "30 %")
        app.press("Avbryt")
        wait_for(lambda: "Ladda ned" in row(app, "Snabb")["buttons"], 5, "Ladda ned again")
        text = row(app, "Snabb")["text"].split(" | ")[-1]
        assert STOR not in pulled(fake) and SMART not in pulled(fake)
    return {"SC-096": f"row back to “{text}” with Ladda ned"}


CHECKS = [
    (["SC-090", "SC-091", "SC-092", "SC-097", "SC-098", "SC-146", "SC-147"],
     sc090_sc091_sc092_sc097_sc098_sc146_sc147_download),
    (["SC-093"], sc093_connection_lost),
    (["SC-094"], sc094_stall),
    (["SC-095"], sc095_disk_full),
    (["SC-142"], sc142_offline),
    (["SC-096"], sc096_cancel),
]
