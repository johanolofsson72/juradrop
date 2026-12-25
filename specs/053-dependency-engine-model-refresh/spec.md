# Spec 053 — dependency-engine-model-refresh

**Track:** spec-only (dependencies, bundled engine, model pins, docs; no new entity, state or transition).
**Created:** 2026-12-25 · **Requested by:** Johan: "analysera och uppdatera saker om något är gammalt", "uppdatera allt även modeller om det behövs, validera lokalt, deploy sedan validera live".

## Problem

- `cargo audit` reports 40 vulnerabilities and `npm audit` 25 (2 critical). The direct offenders `zip` 0.6, `quick-xml` 0.36 and `lopdf` 0.34 parse untrusted user documents.
- The bundled Ollama is v0.24.0; upstream is v0.40.26. Upstream split the runner into `llama-server` plus libraries (finding F001), so `fetch-ollama.sh` can no longer copy one file.
- The model pins (`llama3.2:1b`, `gemma3:4b`, `gemma3:12b`) predate Gemma 4 and Qwen 3.5.
- The vitest suite is red on Node 26 (58 failures): Node now defines its own `localStorage` global.
- Majors were deferred in spec 052 (finding F004).

## Functional requirements

- **FR-001** Every JS and Rust dependency moves to its latest stable release. One that cannot is listed under "Held back" with the blocker.
- **FR-002** No known vulnerability remains in a crate or package that JuraDrop can upgrade. Any remaining advisory is listed with its path and reachability.
- **FR-003** The bundle ships Ollama v0.40.26 with every file the GGUF runner needs on arm64 and x86_64, SHA-256 pinned. MLX libraries are left out: no JuraDrop tier uses an MLX model.
- **FR-004** A tier's model is replaced only when the candidate does better on the app's own prompts and fixtures and suits the tier's hardware. A newer date alone is not a reason.
- **FR-005** Sizes shown in the UI, the disk check, the ETA and the docs match the pinned models.
- **FR-006** `minimumSystemVersion` and the docs state what the bundled engine supports.
- **FR-007** All suites are green on current Node and Rust, and the UI matches the pre-upgrade screenshots.
- **FR-008** A release is cut, built, signed, notarized, smoke-tested from the downloaded DMG and published; the live updater manifest is verified.

## Clarifications

### Session 2026-12-25 (auto-picked, recommended)

- Q: Are majors in scope? → A: Yes. Johan: "uppdatera allt". This lifts the 052 safe-only limit.
- Q: Who triggers and publishes the release? → A: Claude, on Johan's explicit "deploy".
- Q: Are pre-releases in scope (Tauri 3 alpha)? → A: No, latest stable only.
- Q: Is the user's old model deleted after an update? → A: No. It may be shared with their own Ollama. The release notes say it can be removed.
- Q: Is the harness migrated to pipeline v2 here? → A: No. It is unrelated to the product.

## Scenarios

No new user-facing scenario. Existing first-run, zone, tier-download and update scenarios are re-verified against the new engine and models.
