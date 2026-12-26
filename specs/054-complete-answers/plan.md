# Plan — 054

- `sidecar/client.rs`: read `done_reason`; map `length` and the engine's context-length refusal to `ClientError::TooLong`; send `truncate: false`, `shift: false`.
- `zones/chunking.rs`: section size per combine strategy, `split_in_two`, count cap 48.
- `zones/sammanfatta.rs`: one work queue instead of the single/multi branches; a too-long section is replaced by its halves.
- `zones/errors.rs`, `tauri-bridge.ts`, `DropZone.errors.ts`: `answer_incomplete`.
- `prompts/combine.rs`: budget test with measured characters per token.
- Tests: client, chunking (with property test), pipeline, and a live check on the real model.
