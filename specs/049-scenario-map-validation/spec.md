# Spec 049 — scenario-map-validation

**Track:** spec-only (verification of shipped behaviour; no new entity, state or transition). Bugs found are fixed here when the fix is smaller than recording it.
**Created:** 2026-06-20 · **Resumed:** 2026-12-25 (round 4) · **Requested by:** register row 049 (H1 finding).

## Problem

`specs/SCENARIOS.md` holds 110 scenarios. After three rounds 36 are `✓`, 58 `◐` and 16 `☐`. The open 74 were left because a normal session never reaches them: first run, downloads, network loss, full disk, the updater and engine crashes. Nobody has seen those paths work.

## Functional requirements

- **FR-001** Every open row is either observed in the real app and marked `✓`, or keeps its status with a named reason.
- **FR-002** `✓` requires the real `JuraDrop.app` (real WKWebView, IPC and Rust core) and an assertion on what the user sees or on the file written. A mocked bridge does not count.
- **FR-003** Only the system outside the app may be simulated: the Ollama endpoint, the network path, the disk and the update server. Each row's evidence names what was simulated.
- **FR-004** The live pass is a repeatable local suite in `tests/live/`, and each check names its SC-id.
- **FR-005** The run never reads or writes the developer's JuraDrop data, installed app or Ollama models.
- **FR-006** A row whose expected outcome the app does not meet is a finding: fixed here, or recorded. The expected outcome is never reworded to match a bug without saying so.
- **FR-007** No new outbound call in the app, and no new seam in release builds.

## Success criteria

- **SC-A** Every one of the 74 open rows has a round-4 result with evidence.
- **SC-B** Rerunning the suite gives the same result.
- **SC-C** `npm test`, `cargo test` and the Playwright suite are green after any fix.

## Clarifications

### Session 2026-12-25

- Q: May Ollama.app be stopped for the port-11434 rows? → A: Yes, quit gracefully, reopen and check (Johan).
- Q: May the run use the real mouse pointer for file drops? → A: Yes (Johan).
- Q: Does a fault-injecting fake Ollama count as runtime evidence? → A (auto): Yes for UI and error handling, since the app under test is real. No for claims about model output, which need the pinned model.
- Q: Is the updater tested against GitHub? → A (auto): No. A throwaway build gets a local endpoint and a throwaway key through a config overlay. Shipped config is unchanged.
- Q: Does the suite run in CI? → A (auto): No, local only (`.claude/rules/github-actions.md`).

## Out of scope

New features, a macOS version matrix, 8 GB hardware, and the H2 integration checkpoint.
