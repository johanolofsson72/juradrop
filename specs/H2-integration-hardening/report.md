# Checkpoint H2 — 2026-12-26

Covers specs 048–053 and 049's fixes. Run on v0.6.1 code.

## Regression
Rust 679, vitest 540, Playwright 49 passed; clippy, rustfmt, ESLint and tsc clean. Live suite: 76 checks passed on the same code (spec 049).
Two bundled-engine tests ignored since June run again: the engine had been panicking on `OLLAMA_ORIGINS` (spec 049).

## Security sweep
- **Critical, fixed:** engine traffic, document text included, followed HTTP_PROXY and the macOS web proxy even for 127.0.0.1. All engine clients now start from `engine_http()`. `tests/no_proxy.rs` failed before the fix.
- **High, spec 054:** cut-off answers accepted as complete (F010).
- **Recorded:** F011–F016. F011, F012, F013 (docx) and F010 were reproduced; the ODT part of F013, F014, F015 and F016 rest on reading the code.
- cargo-audit: eight advisories for `zip` 8.6.0, all through `docx-rs` 0.4.22 (latest). They concern `extract()`, `ZipStreamReader`, legacy decoders and AES; `docx-rs` reads named entries with only deflate enabled, so none is reachable.
- npm audit: `minimatch` through Stryker, dev only. gitleaks: five hits, all made-up keys in the scanner's own tests.

## Scenario map
SC-167..172 added. SC-025 had been ✓ but was wrong; back to ◐ here and proven in spec 054.

## Mutation spot-check
| Scope | Killed | Survived | Result |
|---|---|---|---|
| Frontend (Stryker) | 429 | 61, plus 12 without coverage | 85.46 % |
| Rust, two of three shards (cargo-mutants; mostly `sidecar/commands.rs`, `updater/commands.rs`, `updater/errors.rs`) | 33 | 76 | **30 %, below the 80 % target** |

The third Rust shard tested nothing: `debug_seam_file_fallback_overrides_when_env_absent` failed in its unmodified copy.
The Rust survivors are mostly Tauri commands that unit tests never call. The live suite drives those paths in the real app, but it is not part of the mutation run. Recorded as a finding.

## After the fixes (v0.6.2)
Rust 691 (3 ignored), vitest 541, Playwright 49. The live suite passed again on the final code, including the real model and the bundled engine.
