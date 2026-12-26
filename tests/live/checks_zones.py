"""Live checks: drop zones, file picker, input formats, diagnostics."""

import hashlib
import time

from harness import SMART, App, CheckFailed, Fake, app_data, make_file, outputs, wait_for, wait_output

ZONE = "Sammanfatta"
SENTENCE = "Avtalet förlängs med tolv månader om ingen part säger upp det i tid. "
LONG = SENTENCE * 900  # ~62 000 characters: three chunks


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def generated(fake):
    return len(fake.log("/api/generate"))


def sc006_unsupported_format():
    doc = make_file("kalkyl.xlsx", b"PK\x03\x04not a document")
    with Fake() as fake, App(fake.url) as app:
        app.ready().drop(ZONE, doc)
        text = app.zone_says(ZONE, "Filformatet stöds inte — dra ett .docx, .pdf, .txt, .md, .rtf eller .odt")
        assert generated(fake) == 0 and not outputs(doc)
        app.zone_says(ZONE, "Släpp .docx", 15)
    return {"SC-006": f"zone shows “{text}”, no engine call, no file, back to idle"}


def sc009_sc149_double_drop():
    doc = make_file("avtal.txt", SENTENCE)
    with Fake(generate=[{"text": "KORT.", "delay": 6}]) as fake, App(fake.url) as app:
        app.ready().drop(ZONE, doc, hold_ms=60, drops=2)
        busy = "Vänta tills föregående dokument är klart"
        try:
            app.zone_says(ZONE, busy, 3)
            said = (True, f"second drop answered “{busy}”")
        except CheckFailed as error:
            said = (False, f"one job only, but the busy message is not shown: {error}")
        cancel_left = "Avbryt" in app.zone_texts(ZONE)
        wait_output(doc)
        time.sleep(7)
        jobs, files = generated(fake), outputs(doc)
    assert jobs == 1 and len(files) == 1, f"{jobs} engine calls, files {files}"
    if said[0] and not cancel_left:
        said = (False, "Avbryt disappears after the second drop")
    return {
        "SC-009": f"two drops {60} ms apart: one engine call, one file ({files[0].name})",
        "SC-149": said,
        "SC-008": said,
    }


def sc012_engine_never_answers():
    doc = make_file("avtal.txt", SENTENCE)
    with Fake(generate=[{"text": "", "delay": 400}]) as fake, App(fake.url) as app:
        app.ready().drop(ZONE, doc)
        started = time.time()
        text = app.zone_says(ZONE, "AI-motorn svarade inte — försök igen", 200)
        waited = time.time() - started
        app.zone_says(ZONE, "Släpp .docx", 15)
        assert not outputs(doc)
    return {"SC-012": f"“{text}” after {waited:.0f} s of silence, no file, zone back to idle"}


def sc014_sc148_existing_result():
    doc = make_file("avtal.txt", SENTENCE)
    with Fake(generate=[{"text": "FÖRSTA."}, {"text": "ANDRA."}]) as fake, App(fake.url) as app:
        before = digest(doc)
        app.ready().drop(ZONE, doc)
        first = wait_output(doc)[0]
        kept = digest(first)
        app.zone_says(ZONE, "Släpp .docx", 20)
        app.drop(ZONE, doc)
        files = wait_output(doc, count=2)
    second = next(p for p in files if p != first)
    assert digest(first) == kept and digest(doc) == before
    assert "ANDRA." in second.read_text() and "FÖRSTA." in first.read_text()
    text = f"second run wrote {second.name}; {first.name} and the source are byte-identical"
    return {"SC-014": text, "SC-148": text}


def sc021_frontmatter():
    front = "---\ntitle: Hemlig rubrik\ntags: [avtal]\n---\n"
    doc = make_file("anteckning.md", front + "# Avtal\n\n" + SENTENCE)
    with Fake(generate=[{"text": "KORT."}]) as fake, App(fake.url) as app:
        app.ready().drop(ZONE, doc)
        result = wait_output(doc)[0].read_text()
        prompt = fake.log("/api/generate")[0]["body"]["prompt"]
    assert "Hemlig rubrik" not in prompt, "frontmatter reached the model"
    assert result.startswith(front), f"frontmatter not restored: {result[:80]!r}"
    return {"SC-021": "frontmatter absent from the prompt and first in the .md result"}


def sc026_partial_failure():
    evidence = []
    for name, steps in {
        "part 2 fails": [{"text": "DEL.", "delay": 1}, {"status": 500}],
        "combine fails": [{"text": "DEL."}, {"text": "DEL."}, {"text": "DEL.", "delay": 1}, {"status": 500}],
    }.items():
        doc = make_file("dom.txt", LONG)
        with Fake(generate=steps) as fake, App(fake.url) as app:
            app.ready().drop(ZONE, doc)
            app.zone_says(ZONE, "Bearbetar del", 10)
            app.zone_says(ZONE, "AI-motorn svarade inte — försök igen", 15)
            calls = generated(fake)
            time.sleep(1)
            assert not outputs(doc), "a partial result was written"
        assert calls == len(steps), f"{name}: expected {len(steps)} engine calls, saw {calls}"
        evidence.append(f"{name} (call {calls})")
    return {"SC-026": " and ".join(evidence) + ": error shown, no file written"}


def sc027_utf16():
    doc = make_file("gammal.txt", SENTENCE.encode("utf-16"))
    with Fake() as fake, App(fake.url) as app:
        app.ready().drop(ZONE, doc)
        text = app.zone_says(ZONE, "Tecken-kodning stöds inte — spara filen som UTF-8 och försök igen")
        assert generated(fake) == 0 and not outputs(doc)
    return {"SC-027": f"“{text}”, no engine call"}


def scanned_pdf() -> bytes:
    """A valid one-page PDF whose only content is an image."""
    image = bytes([120, 160, 200] * 64)
    draw = b"q 400 0 0 400 100 200 cm /Im0 Do Q"
    objects = [
        b"<< /Type /Catalog /Pages 2 0 R >>",
        b"<< /Type /Pages /Kids [3 0 R] /Count 1 >>",
        b"<< /Type /Page /Parent 2 0 R /MediaBox [0 0 595 842] /Contents 4 0 R "
        b"/Resources << /XObject << /Im0 5 0 R >> >> >>",
        b"<< /Length %d >>\nstream\n%s\nendstream" % (len(draw), draw),
        b"<< /Type /XObject /Subtype /Image /Width 8 /Height 8 /ColorSpace /DeviceRGB "
        b"/BitsPerComponent 8 /Length %d >>\nstream\n%s\nendstream" % (len(image), image),
    ]
    out, offsets = b"%PDF-1.4\n", []
    for number, body in enumerate(objects, 1):
        offsets.append(len(out))
        out += b"%d 0 obj\n%s\nendobj\n" % (number, body)
    xref = len(out)
    out += b"xref\n0 6\n0000000000 65535 f \n" + b"".join(b"%010d 00000 n \n" % o for o in offsets)
    return out + b"trailer\n<< /Size 6 /Root 1 0 R >>\nstartxref\n%d\n%%%%EOF\n" % xref


def sc028_scanned_pdf():
    doc = make_file("skannad.pdf", scanned_pdf())
    with Fake() as fake, App(fake.url) as app:
        app.ready().drop(ZONE, doc)
        text = app.zone_says(ZONE, "Hittade ingen text att läsa i PDF-filen — skannade bilder stöds inte än")
        assert generated(fake) == 0 and not outputs(doc)
    return {"SC-028": f"“{text}”, no engine call"}


def sc029_chunk_ceiling():
    doc = make_file("handbok.txt", SENTENCE * 5000)  # ~345 000 characters
    with Fake(generate=[{"text": "DEL."}]) as fake, App(fake.url) as app:
        app.ready().drop(ZONE, doc)
        result = wait_output(doc, 60)[0].read_text()
        calls = generated(fake)
    notice = next((l for l in result.splitlines() if "Bara början av dokumentet bearbetades" in l), None)
    assert notice, f"no disclaimer in the result: {result[:300]!r}"
    assert calls > 18, f"expected at least 18 parts and a combine pass, saw {calls}"
    return {"SC-029": f"{calls - 1} parts processed, result says “{notice.strip()[:120]}”"}


def sc072_sc071_picker():
    with Fake() as fake, App(fake.url) as app:
        app.ready().press(f"Välj fil för {ZONE}")
        panel = lambda: [n for n in app.nodes() if n["role"] == "AXButton"  # noqa: E731
                         and n["title"] in ("Avbryt", "Cancel")]
        wait_for(panel, 10, "the native file picker")
        app.press(panel()[0]["title"])
        wait_for(lambda: not panel(), 5, "the picker to close")
        app.zone_says(ZONE, "Släpp .docx")
        assert generated(fake) == 0
    return {"SC-072": "native picker cancelled: zone idle, no engine call"}


def sc005_sc071_engine_not_ready():
    doc = make_file("avtal.txt", "Avtalet gäller.")
    with Fake(tags_delay=9) as fake, App(fake.url) as app:
        text = app.zone_says(ZONE, "Startar AI", 8)
        try:
            app.press(f"Välj fil för {ZONE}", timeout=1)
            picker = "pressable"
        except CheckFailed as error:
            picker = "disabled" if "disabled" in str(error) else "missing"
        app.drop(ZONE, doc)
        assert app.sees("Startar AI"), "the engine was ready before the drop"
        time.sleep(1)
        early = generated(fake)
        fake.set(tags_delay=0)
        app.ready()
        time.sleep(1)
        assert early == generated(fake) == 0 and not outputs(doc), "the refused drop was processed"
    return {
        "SC-005": f"zone says “{text}...”, dropped file ignored, nothing sent to the engine",
        "SC-071": (picker != "pressable", f"“Välj fil” is {picker} while the zone says “{text}...”"),
    }


def sc084_diagnostics():
    secret = "HEMLIGTEXT-4711"
    doc = make_file("hemligt.txt", secret + " " + SENTENCE)
    with Fake(generate=[{"status": 500}]) as fake, App(fake.url) as app:
        app.ready()
        folder = app_data(app.home) / "diagnostics"
        app.drop(ZONE, doc)
        app.zone_says(ZONE, "AI-motorn svarade inte — försök igen")
        off = [p.name for p in folder.rglob("*.log")] if folder.exists() else []
        assert not off, f"logged while off: {off}"
        app.press("Inställningar")
        app.press("Spara felsökningslogg lokalt")
        time.sleep(1)
        app.close_panel()
        app.gone("FELSÖKNINGSLOGG")
        app.zone_says(ZONE, "Släpp .docx", 20)
        app.drop(ZONE, doc)
        app.zone_says(ZONE, "AI-motorn svarade inte — försök igen")
        time.sleep(0.5)
        files = {p.name: p.read_text() for p in folder.iterdir()}
        settings = app_data(app.home) / "settings.json"
        stored = settings.read_text() if settings.exists() else ""
    logged = "\n".join(files.values())
    assert "model_error" in logged, f"no failure event: {files}"
    assert secret not in logged and "hemligt" not in logged, "document text or file name in the log"
    assert "diagnost" not in stored, "consent mixed into settings.json"
    return {"SC-084": f"off: nothing logged. On: {sorted(files)} hold the event tag, no text or file name"}


def sc106_multichunk_anonymise():
    doc = make_file("protokoll.txt", LONG)
    with Fake(generate=[{"text": "[Person 1] sade upp avtalet."}]) as fake, App(fake.url) as app:
        app.ready().drop("Anonymisera", doc)
        result = wait_output(doc, 30)[0].read_text()
        calls = generated(fake)
    notice = next((l for l in result.splitlines() if "flera delar" in l), None)
    assert calls >= 2 and notice, f"{calls} calls; {result[:300]!r}"
    return {"SC-106": f"{calls} parts, result opens with “{notice.strip()[:140]}”"}


def sc168_cut_off_answer():
    cut = {"text": "HALV", "done_reason": "length"}
    zone = "Till engelska"
    doc = make_file("avtal.txt", SENTENCE * 60)
    with Fake(generate=[cut, {"text": "PART ONE."}, {"text": "PART TWO."}]) as fake, App(fake.url) as app:
        app.ready().drop(zone, doc)
        result = wait_output(doc, 30)[0].read_text()
        assert generated(fake) == 3
    assert "PART ONE.\n\nPART TWO." in result and "HALV" not in result, result
    doc = make_file("kort.txt", SENTENCE)
    with Fake(generate=[cut]) as fake, App(fake.url) as app:
        app.ready().drop(zone, doc)
        said = app.zone_says(zone, "Svaret blev inte komplett. Försök igen med ett kortare dokument.", 15)
        time.sleep(1)
        assert not outputs(doc), "an incomplete answer was written"
    return {"SC-168": f"cut-off section split in two, both halves in the file; one that cannot be split: “{said}”, no file"}


CHECKS = [
    (["SC-168"], sc168_cut_off_answer),
    (["SC-005", "SC-071"], sc005_sc071_engine_not_ready),
    (["SC-006"], sc006_unsupported_format),
    (["SC-009", "SC-149", "SC-008"], sc009_sc149_double_drop),
    (["SC-012"], sc012_engine_never_answers),
    (["SC-014", "SC-148"], sc014_sc148_existing_result),
    (["SC-021"], sc021_frontmatter),
    (["SC-026"], sc026_partial_failure),
    (["SC-027"], sc027_utf16),
    (["SC-028"], sc028_scanned_pdf),
    (["SC-029"], sc029_chunk_ceiling),
    (["SC-072"], sc072_sc071_picker),
    (["SC-084"], sc084_diagnostics),
    (["SC-106"], sc106_multichunk_anonymise),
]
