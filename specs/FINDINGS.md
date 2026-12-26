# Findings

Things the pipeline found that are NOT yet register rows, and may never be.

A spec records what it found here and keeps going. Every 5 ticked specs these are presented as one
batch and the developer decides per finding: fix it now, make it a row, or drop it. That review is
the only thing that grows the register — see `.claude/rules/carve-budget.md`.

This file is git-tracked on purpose: a finding one lane records is one the other must see.

Status: `[ ]` open · `[x]` decided (the decision is on the line)

## Open

- [x] F001 — gap — 2026-09-25 · from spec 050 — Ollama v0.34.x no longer embeds the runner: it needs llama-server + libllama/libggml/MLX dylibs beside the binary; fetch-ollama.sh copies only 'ollama'. Bump needs bundling rework + Mac runtime test (050 FR-012 deferred)  →  done in spec 053 (ESLint 10 and TypeScript 7 held back, see its spec)
- [ ] F002 — test — 2026-09-25 · from spec 050 — status-store.ts mutation score 76% (<80): survivors are pre-existing seed literals (initialStatus/seedSnapshot) + console.error strings
- [ ] F003 — ux — 2026-09-25 · from spec 050 — Every idle zone shows a '[ docx ]' badge although output mirrors the input format (txt/md stay txt/md)
- [x] F004 — debt — 2026-09-25 · from spec 052 — Deferred major upgrades (safe-only per Johan): React 19, Vite 8 + plugin-react 6, Tailwind 4, TypeScript 7, ESLint 10, vitest 5, jsdom 30, Stryker 10, thiserror 2, zip/quick-xml majors. Each needs its own spec + visual check on a Mac  →  done in spec 053 (ESLint 10 and TypeScript 7 held back, see its spec)
- [x] F005 — tooling — 2026-09-25 · from spec 052 — npm update hits an arborist bug ('edgesOut' of null) around vitest's peer set; @testing-library/dom is now an explicit devDependency so --legacy-peer-deps can't silently drop it again  →  done in spec 053 (ESLint 10 and TypeScript 7 held back, see its spec)
- [ ] F006 — gap — 2026-12-25 · from spec 053 — A crash or power cut during a model download can leave zero-byte *-partial-N files; Ollama then fails every retry with 'EOF' (server/download.go readPart, same in 0.24 and 0.40.26), so the user is stuck until the files are removed by hand
- [ ] F007 — defect — 2026-12-26 · from spec 049 — With the model already installed but consent not yet given, the settings gear works behind the welcome wizard (use-settings-panel.ts wizardUp knows only two states)
- [ ] F008 — idea — 2026-12-26 · from spec 049 — Anonymisera on a text without personal data returns it unchanged and never says that nothing was found; the map had assumed such a note
- [ ] F009 — defect — 2026-12-26 · from spec 049 — When the bundled engine crashes, its llama-server child keeps running with the model in memory (several GB) until logout; the pidfile reaper only knows the serve process
