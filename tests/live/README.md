# Live scenario suite

Starts the real `JuraDrop.app`, reads its window through the accessibility tree, drops real files with
the mouse and compares what a user would see with the rows in `specs/SCENARIOS.md`. Spec 049.

It moves the pointer, opens windows and takes about 30 minutes, so it runs by hand on a Mac and never in
CI. The terminal needs the Accessibility permission. Each run gets its own temporary home; your JuraDrop
data and `~/.ollama` are not used.

```bash
npm run tauri build -- --debug --target aarch64-apple-darwin --bundles app
cd tests/live
python3 run_live.py zones first-run tiers startup   # groups
python3 run_live.py sc006_unsupported_format        # one check
```

Results go to `results.json` in `$JURADROP_LIVE_WORK` (a temporary folder by default).

| Group | Needs |
|---|---|
| `zones`, `first-run`, `tiers`, `startup` | Nothing more. The engine is `fake_ollama.py`. `sc162` also needs an older build in `JURADROP_LIVE_OLD_APP`. |
| `updater` | Two builds with a config overlay: a throwaway updater key, endpoint `http://127.0.0.1:18500/latest.json` and `dangerousInsecureTransportProtocol`. `JURADROP_LIVE_APP` is the lower version, `JURADROP_LIVE_NEXT_APP` the folder with the higher one's `.app.tar.gz` and `.sig`. |
| `real-model` | `JURADROP_LIVE_ENGINE`, the address of an Ollama with the Smart model. Downloads a few hundred MB. |
| `engine` | `JURADROP_LIVE_MODELS`, a model folder with the Smart model, and a free engine port. If an Ollama runs on this Mac, build from a copy of the source with 11434 replaced in `sidecar/client.rs` and `sidecar/manager.rs`, and set `JURADROP_LIVE_PORT`. |
