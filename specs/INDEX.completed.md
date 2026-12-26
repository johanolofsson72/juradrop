# Completed spec rows (full text)

Verbatim long form of ticked rows from `specs/INDEX.md`. Not read during a spec.

## 001 — tauri-bootstrap

- [x] 001 — tauri-bootstrap — light — scaffold Tauri 2.x + React + TypeScript + Tailwind + shadcn/ui, empty window, package.json scripts wired

## 002 — ollama-sidecar-poc

- [x] 002 — ollama-sidecar-poc — full — bundle Ollama binary, start/stop lifecycle from Rust, prove first-launch model pull + one inference round-trip works end-to-end

## 003 — first-zone-sammanfatta

- [x] 003 — first-zone-sammanfatta — full — one drop zone ("Sammanfatta"), .docx in → .docx sidecar out, full state machine (idle → dragover → processing → success/error), Swedish error states

## 004 — all-six-zones

- [x] 004 — all-six-zones — light — extend to 2×3 grid: TillEngelska, TillSvenska, Sammanfatta, Punktlista, Anonymisera, Förenkla; per-zone system prompts in src-tauri/src/prompts/

## 005 — additional-input-formats

- [x] 005 — additional-input-formats — light — add .pdf (via pdf-extract), .txt, .md input parsers; mirror-input output rules

## 006 — signing-and-ci

- [x] 006 — signing-and-ci — spec-only — Apple Developer cert into GitHub Secrets, tauri-action workflow, first signed + notarized DMG to GitHub Releases on tag push

## 007 — auto-updater

- [x] 007 — auto-updater — full — wire Tauri's built-in updater (signed manifest, restart prompt, update state machine), test v0.1 → v0.2 path end-to-end

## 008 — first-run-wizard

- [x] 008 — first-run-wizard — full — welcome screen, model download progress UI, first-launch state (not-downloaded → downloading → ready), graceful resume on network drop

## 009 — long-tail-formats

- [x] 009 — long-tail-formats — light — best-effort .rtf, .pages, .odt input; degrade to "format not supported" with named-format Swedish error when extraction fails

## 010 — settings-panel

- [x] 010 — settings-panel — light — gear-icon slide-in panel, model selector ("Snabb / Smart / Stor"), appearance follows system, About section

## 011 — error-recovery

- [x] 011 — error-recovery — full — sidecar crash detection + auto-restart (one retry), Swedish failure messages, no stack traces leaked to UI, telemetry-free

## 012 — polish-and-public-beta

- [x] 012 — polish-and-public-beta — spec-only — final pass before public announcement: README polish, screenshots, beta test with 3+ Swedish law students, fix surfaced rough edges

## 013 — nine-zones-and-real-fixtures

- [x] 013 — nine-zones-and-real-fixtures — full — add Kontakter/Generera/Kallor zones (6→9), per-zone + chrome-bar help system, real binary document fixtures, un-ignored zone-pipeline integration tests, mock-Ollama test seam, constitution bump 1.0.0→1.1.0

## 014 — anonymisera-pii-sweep

- [x] 014 — anonymisera-pii-sweep — full — deterministic PII-residue sweep on Anonymisera output; flag missed personnummer/e-post/telefon in the sidecar (output-side privacy safety net)

## 015 — parser-fuzzing

- [x] 015 — parser-fuzzing — spec-only — robustness battery for the docx/pdf/rtf/odt/txt/md extractors; malformed/crafted input must never panic, hang, or leak a stack trace (reclassified light→spec-only: hardening-as-tests, no new entities/state, no `.allium`)

## 016 — click-to-browse-fallback

- [x] 016 — click-to-browse-fallback — light — click-to-open native file picker per zone as a keyboard/accessibility alternative to OS drag-drop

## 017 — concurrency-stress

- [x] 017 — concurrency-stress — spec-only — integration tests for simultaneous multi-zone drops + cross-zone resource contention + auto-clear timer races

## 018 — real-ollama-slow-suite

- [x] 018 — real-ollama-slow-suite — spec-only — gated real-`gemma3:4b` per-zone inference suite (runs `#[ignore]`'d / hardware, like sidecar_roundtrip) to catch prompt + model-version regressions

## 019 — macos-ui-test-harness

- [x] 019 — macos-ui-test-harness — research — evaluate XCUITest / accessibility-API harness to drive the real WKWebView (CLOSED 2026-06-05 as superseded: the research conclusion — Option A, a Swift XCUITest target — IS spec 037, now unblocked and executed; no separate 019 work remains)

## 020 — release-signing-dmg

- [x] 020 — release-signing-dmg — spec-only — produce the first signed + notarized DMG (DONE 2026-05-29: the 6 Apple secrets were set, the v0.1.0 tag was cut at c78d2dc, CI built + signed with Developer ID + notarized the universal DMG + updater manifest, and it was published as the v0.1.0 beta pre-release; the DMG was installed + verified in a Parallels macOS guest)

## 021 — hardware-verification-run

- [x] 021 — hardware-verification-run — spec-only — execute the deferred wall-clock success criteria on a real M-series Mac (DONE 2026-05-29, FUNCTIONAL: verified end-to-end in a Parallels macOS guest — nine zones, on-demand model download, document processing, and opening the output .docx in Word all work. NOTE: the strict wall-clock TIMING numbers (≤60s cold launch, ≤90s pull, ≤2s tier-apply, ≤100ms transitions) were NOT measured — a VM is slower than bare metal (limited Metal/GPU), so those timing SCs remain informally-passing-only; re-measure on a native M-series Mac if exact numbers are ever needed)

## 023 — frontend-error-boundary

- [x] 023 — frontend-error-boundary — light — React error boundary so a render crash shows a Swedish honest-failure message instead of a white screen (Principle VIII on the frontend)

## 024 — large-file-guard

- [x] 024 — large-file-guard — light — pre-read file-size cap returning a friendly Swedish "filen är för stor" error instead of reading a multi-GB file into memory (OOM risk)

## 025 — local-crash-diagnostics

- [x] 025 — local-crash-diagnostics — full — opt-in (default OFF), local-only, content-scrubbed diagnostics log the user can inspect; enum-only API so document content CANNOT be logged; consent stored separately to keep SettingsSnapshot's 2-field privacy invariant intact (deferred from spec 011)

## 022 — prompt-injection-framing

- [x] 022 — prompt-injection-framing — light — wrap the dropped document in explicit delimiters + a system-prompt guard so the model treats it as DATA not instructions (except Generera, whose input IS the instruction); harden the untrusted-document → prompt seam

## 027 — on-demand-tier-download

- [x] 027 — on-demand-tier-download — full — make the settings "Ladda ned" button actually pull a chosen tier's model on demand (Snabb llama3.2:1b / Stor gemma3:12b) via /api/pull with streaming progress in the panel, downloading/error/cancel states, disk-full + network-drop handling, auto-flip the row to selectable on completion; replaced the spec-010 emit-into-the-void stub (subscribeTierDownloadRequested was wired nowhere)

## 029 — silence-pdf-extract-noise

- [x] 029 — silence-pdf-extract-noise — spec-only — pdf-extract 0.7.12 emits unconditional `println!` "missing char … falling back to encoding" to STDOUT during PDF font decoding (dev-terminal spam; no log-crate knob exists). Wrap the `extract_text_from_mem_by_pages` call in a mutex-guarded stdout→/dev/null redirect (unix dup2, restored after) so the noise is suppressed without touching extracted text. Safe: all JuraDrop logging uses eprintln!/stderr. Output byte-identical (test-locked)

## 028 — remove-pages-support

- [x] 028 — remove-pages-support — spec-only — remove .pages from the supported input formats (modern Pages v5+ stores content as Snappy+Protobuf .iwa, not extractable; confirmed broken in the field via diagnostics.log pages_parse_error ×2 on svensk.pages). Drop InputFormat::Pages + pages_extract; route any dropped .pages (zip OR legacy dir bundle) to an honest, ACTIONABLE Swedish message ("exportera till Word/PDF i Pages först") instead of a misleading parse error; purge .pages from all nine hint strings, the invalid-format copy, README, fixtures, and tests

## 026 — resilient-ollama-and-drop-ux

- [x] 026 — resilient-ollama-and-drop-ux — full — coexist with a user's own Ollama on 127.0.0.1:11434 (detect + reuse it and mark the sidecar Ready, or an honest Swedish error — NEVER silently disable every zone behind a "ready" header); per-zone readiness reflects TRUE readiness; drag-over zone highlight + correct macOS drop cursor + clickable "Välj fil"; 1160×760 startup so all nine zones show

## 030 — strict-csp

- [x] 030 — strict-csp — full — replace `csp: null` with a locked-down Content-Security-Policy that forbids all WKWebView network egress except localhost Ollama (127.0.0.1:11434) + ipc; turns Principle I from a promise into a structural wall. Frontend is fully local so no functional cost (DONE 2026-06-02)

## 031 — ci-on-push

- [x] 031 — ci-on-push — spec-only — add `ci.yml` running the existing gate sweep (eslint/typecheck/vitest/fmt/clippy-strict/cargo test) on push to main + pull_request, not only on `v*.*.*` release tags, so every commit is verified by automation (DONE 2026-06-02)

## 032 — dependency-audit

- [x] 032 — dependency-audit — spec-only — wire `cargo audit` + `npm audit --omit=dev` into CI and add Dependabot; guards the untrusted-document parser crates (pdf-extract/docx-rs/rtf-parser/zip/quick-xml) against future CVEs. Extends the fetch-ollama.sh pinned-SHA discipline to the whole dep tree (DONE 2026-06-02)

## 033 — frontend-playwright-smoke

- [x] 033 — frontend-playwright-smoke — light — replace the `placeholder.spec.ts` (1+1===2) with real Playwright smoke tests driving the React frontend via Vite dev + a mocked Tauri IPC bridge (window.__TAURI_INTERNALS__); unblocks the testable part of spec 019 without a native WKWebView WebDriver (DONE 2026-06-03)

## 034 — tier-download-pull-timeout

- [x] 034 — tier-download-pull-timeout — light — /tla GAP-1: `OllamaClient::pull` has no read/idle timeout, so a silently-stalled tier download hangs in `downloading` forever (only Avbryt escapes). Add a read/idle timeout → Error(network) so the existing retry path takes over; test that a stalled pull settles without user action; fold in the benign already_pulled TOCTOU clarifying comment. Updates spec 027's .allium liveness assumption

## 035 — unwrap-audit

- [x] 035 — unwrap-audit — spec-only — audit the 167 non-test `unwrap()`/`expect()`/`panic!`/`unreachable!` sites; convert any on the document-processing hot path to honest `ZoneFailure`s (Principle VIII), leave benign mutex locks; add a scoped `clippy::unwrap_used`/`expect_used` lint on the command + parsing modules to ratchet it down

## 036 — study-method-zones

- [x] 036 — study-method-zones — light — three new study-method drop zones (9→12 grid): Identifiera rättsfrågorna (issue-spotting), Strukturera (IRAC) (reshape an answer into rättsfråga→gällande rätt→subsumtion→slutsats), Förklara begreppen (extract + define legal jargon in plain Swedish). All transform/extract the DROPPED document only — deliberately NOT a citation/lagrum-hunting zone (local-model hallucination of SFS/NJA references is actively harmful for a law student; rejected per Principle VIII)

## 037 — native-window-smoke

- [x] 037 — native-window-smoke — full — the spec-019 Option A made real: a Swift XCUITest target driving the built `.app` via the spec-016 "Välj fil" accessibility affordance (drag-drop is NOT a11y-drivable), asserting the twelve zones render + sidecar-on-pick for ≥1 zone. This is the TRUE native-WKWebView coverage that spec 033's Chromium+mocked-IPC harness deliberately cannot provide. AMENDED 2026-06-05 (user decision): LOCAL-ONLY — XCUITest runs via a local script + quickstart, NO macOS CI workflow (github-actions budget rule: macOS runners bill 10×); hardware blocker lifted (Xcode 26.5 + GUI session verified on this machine).

## 038 — chunked-summarization

- [x] 038 — chunked-summarization — full — field bug (tester Meja, 2026-06-04): 30/100-page documents only get their beginning processed. Root cause: `TRUNCATION_CHAR_LIMIT = 24_000` hard cut in extract.rs:20 (no chunking, no map-reduce) AND no `num_ctx` on the Ollama GenerateRequest (client.rs:251), so the model's default context may clip even the truncated input a second time. Fix: map-reduce over chunks (chunk → per-chunk pass → combine pass) + explicit `num_ctx` for the transform zones that consume full documents; keep the honest truncation disclaimer only for whatever genuinely cannot fit

## 039 — anonymisera-hardening

- [x] 039 — anonymisera-hardening — light — field bug (Meja): anonymisera only reliably replaces names; addresses/phones/personnummer/emails leak through (the prompt never mentions telefon/e-post, and gemma3:4b misses even prompted categories — IMG_2908 shows a raw personnummer in the output). Fix: deterministic regex REPLACEMENT of structured PII (personnummer/telefon/e-post — reuse pii_sweep.rs's existing regexes) so those can never leak, extend the prompt to cover telefonnummer + e-post, LLM handles only fuzzy PII (names, free-text addresses); keep the pii_sweep warning as the final verification net

## 040 — kontakter-per-person

- [x] 040 — kontakter-per-person — light — field UX (Meja): kontakter groups output per category (## Namn / ## Adresser / …) as the prompt demands (kontakter.rs:9); should group per PERSON (## David Dahl → his address/phone/email) so details are linked to their owner. Design for 4b-model mispairing: unattributable details land in an "Övriga uppgifter" section rather than being force-paired

## 041 — custom-instructions

- [x] 041 — custom-instructions — full — field request (Meja): let the user give per-drop instructions to the model (e.g. "translate but keep the quoted sections in Swedish"). No mechanism exists today (SettingsSnapshot is deliberately 2-field; no prompt-override surface). New UI affordance + a prompt-assembly slot that sits ABOVE the spec-022 anti-injection framing (user instructions are trusted; document content stays DATA) — must not reopen the injection seam. Privacy-clean: instructions go to localhost like everything else and are never persisted

## 042 — privacy-visibility

- [x] 042 — privacy-visibility — light — field insight (Meja, user directive 2026-06-04): the tester believes the AI fetches information from the internet; the local-only guarantee is structurally true (spec 030 CSP wall, localhost-only inference) but INVISIBLE. Make "ingenting lämnar din dator" unmissable: persistent UI affordance (e.g. footer/badge near the grid in humanizer-reviewed Swedish), reinforced first-run wizard copy explaining the model lives ON the Mac and works offline, README/help section. Honest framing only — state exactly what the app does (one model download at install, updater check) and that documents/results never leave the machine; frontend-design + humanizer gates apply

## 043 — hygiene-sweep

- [x] 043 — hygiene-sweep — spec-only — three carried observations, fixed with test coverage: (1) HelpPanel.tsx ALL_FORMATS still renders a PAGES badge (spec-028 purge miss — .pages is unsupported and every other surface says so); (2) README:14/16/47 still say nio zoner/3×3-rutnät (stale since 036's twelve-zone 3×4 grid); (3) the spec-017 concurrency_stress TillEngelska 20s-timeout flake (fired ~3/8 full-suite runs on 2026-06-04; passes in isolation — likely timeout headroom under parallel load, diagnose + stabilize)

## 047 — hel-rads-adress

- [x] 047 — hel-rads-adress — light — andra live-testet (Johan, 2026-06-08 10:17, samma fältdoc): 046 scrubbar gatan men ger fragmenterat 'Adress 1, [Postnr 1] Stockholm' OCH modellen strippar hakparenteserna ([Adress 1]→Adress 1) p.g.a. den konkurrerande fri-text-instruktionen 'Ersätt varje adress med Adress 1'. Johans önskemål: anonymisera HELA adressraden (gata + postnummer + ort) till ett enda [Adress N], t.ex. 'Lökgatan 1, 32456 Stockholm' → '[Adress 1]'. Fix: ny RE_ADRESS_FULL (gata + ev. komma + postnummer SPLITTAT-ELLER-OSPLITTAT + ort) som via leftmost-longest slår de partiella mönstren och kollapsar raden till [Adress N]; det osplittade 5-siffriga postnumret (32456) blir entydigt i adresskontext (gata före, ort efter) trots att RE_POSTNUMMER ensamt kräver mellanslag. Beslut (AskUserQuestion): TA BORT fri-text-instruktionen 'Adress 1/2' ur prompten → [Adress N] behåller hakparenteserna som de andra platshållarna (modellen slutar strippa); priset = suffixlösa gator (Polhem 3, Box 1234) tappar modell-fallbacken, täcks av disclaimern. Staden och osplittat postnummer åker med i [Adress N]; ensamt postnummer → [Postnr N] oförändrat

## 046 — gatuadress-anonymisering

- [x] 046 — gatuadress-anonymisering — light — live-test finding (Johan, 2026-06-08, drop av postnummer-adresser-kantfall.docx på riktiga gemma3:4b): postnummer scrubbas perfekt men GATUADRESSERNA ligger kvar i klartext (Storgatan 5, Lillgatan 12B, Vasagatan 1, Hamngatan 8) — 4b struntar i prompt-instruktionen "Ersätt varje adress med Adress 1" (039/044-lärdomen igen), och 045:s address-ankare kan inte larma eftersom vi scrubbade bort postnumret = signalen. Fix: deterministisk RE_ADRESS för svenska gatuformer (gatunamn + typsuffix -gatan/-vägen/-gränd/-stigen/-allén/-torget + husnummer+ev. bokstav) → [Adress N], scrubbas FÖRE modellen precis som postnummer/PII (samma pii_scrub/pii_sweep-arkitektur, femte kategori). Husnummer KRÄVS (annars för tvetydigt); capitalization krävs (sänker false positives); tvetydiga bara-suffix (plan/led/ring) uteslutna (plan 3 = våning). FOLDAR IN gammalt latent fel: RE_PHONE har bara 3 siffergrupper efter riktnumret så 070-123 45 67 tappar sista paret (→ '[Telefon 1] 67'); utöka till 4 grupper. Bevisas mot exakt detta fältdokument

## 045 — postnummer-anonymisering

- [x] 045 — postnummer-anonymisering — light — field finding (Meja, 2026-06-08): anonymisera does not touch postnummer at all, and street addresses are model-only with no safety net. Add postnummer to BOTH layers per the 014/039 shared-pattern discipline — deterministic scrub of the canonical `NNN NN` spaced form → `[Postnr N]` BEFORE the model (precise spaced-grouping regex so amounts/case-numbers are NOT corrupted) AND the pii_sweep residue net; use a surviving postnummer as an address-line ANCHOR in the sweep warning so a leaked street address gets flagged. Unspaced bare 5-digit forms stay the model's job (too ambiguous to scrub safely)

## 044 — citatbevarande

- [x] 044 — citatbevarande — light — field finding (Johan, manuell testning 2026-06-05): "behåll citaten på svenska" är empiriskt OMÖJLIGT för gemma3:4b/12b som modellbeteende (7 promptvarianter, 0 lydnad) — men trivialt som STRUKTUR: maska citerade spann ("…"/&quot;-par) till [CITAT N]-platshållare FÖRE modellen (före chunkning — 039:s globala-index-läxa), översätt runt dem, återställ originalcitaten ordagrant EFTER combine. Modellen kan inte översätta det den aldrig ser — 039-arkitekturens mönster återanvänt för citat. Trigger: deterministisk frasdetektering ("behåll citat" i instruktionsfältet) + översättningszonerna; prompt-tillägg om att [CITAT N]-markörer återges exakt

## H1 — integration-hardening

- [x] H1 — integration-hardening — checkpoint — full-system regression + adversarial privacy/security sweep + mutation-test gate (Stryker + cargo-mutants) + PBT fuzzing of the PII core, after 47 completed specs (retroactive first checkpoint; cadence per `.claude/rules/spec-hardening.md`)

## 048 — pii-scrub-overlap-resolution

- [x] 048 — pii-scrub-overlap-resolution — full [hardened] — H1 PBT finding: when a postnummer's digit run is whitespace-adjacent to a phone with no separating non-`[\s-]` char ("100 00 01-000 00 00"), `find_iter`'s greedy match bridges the boundary, the bridging span loses the leftmost-longest contest, and the phone survives the scrub (the output sweep nets it, so no silent leak — but the scrub should be complete). Fix: after the leftmost-longest sweep, re-scan the uncovered gaps for further matches until stable, so an overlapping-but-discarded candidate's clean sub-span is reconsidered. Re-enable the strong PBT property (bare-space-joined generator) once green. Hardened (privacy core)

## 049 — scenario-map-validation

- [x] 049 — scenario-map-validation — spec-only — H1 finding: the BLOCKING `specs/SCENARIOS.md` scenario map was never created across all 47 specs (the hooks are advisory-only). A DERIVED scaffold now exists (committed 410176d during the H1 fleet sync: use-case diagram + per-feature flowcharts + 79 SC-ids across the 12 zones + settings/wizard/updater/CSP, every row honestly `☐ mapped`, provenance-noted as un-validated). Remaining work: VALIDATE it through the scenario interview (`.claude/rules/scenarios.md`) — confirm the four-state coverage (success / specific error / empty / loading) per scenario at runtime and flip `☐ → ◐ → ✓`; fill any gaps the interview surfaces. Do NOT mark `✓` without observing real behaviour

## 050 — reliability-fixes

- [x] 050 — reliability-fixes — full track [hardened] — updater restart on macOS, first-run consent/pull recovery (TLA+-verified), 90 s stall instead of 5-min cap, docx model label, Cmd+Q stops Ollama, no silent IPC failures, WebView shell perms removed

## 051 — startup-tips-whats-new

- [x] 051 — startup-tips-whats-new — light track — bundled Swedish tip card on every launch (toggle in Settings, localStorage) + one-time "Nytt i versionen" card after an update; no network

## 052 — release-tooling-docs

- [x] 052 — release-tooling-docs — spec-only — one-command version bump/CHANGELOG cut script, Swedish user guide, README refresh, safe dependency upgrades, Node 22 in CI; then cut v0.5.0

## 053 — dependency-engine-model-refresh

- [x] 053 — dependency-engine-model-refresh — spec-only — all dependencies to latest stable, bundled Ollama v0.40.26, re-evaluated model pins, green on current Node/Rust; release + live check
