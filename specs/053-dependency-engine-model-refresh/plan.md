# Plan — 053

1. Capture UI screenshots on the old stack.
2. JS majors, then fix the fallout: test storage global, Tailwind 4, React 19 types, ESLint 10, Vite 8, Stryker 10.
3. Rust: latest compatible, then the parser, HTTP, error and hash majors.
4. Engine: `fetch-ollama.sh` places the binary, `llama-server` and the libraries; `tauri.conf.json` bundles them.
5. Models: run the app's prompts over the fixtures for the current and candidate models, compare, then update pins and sizes.
6. Verify: lint, tsc, vitest, Playwright, cargo fmt/clippy/test, audits, real-model suite, built app.
7. Release per `.claude/docs/deployment.md`; verify the DMG and the live manifest.
