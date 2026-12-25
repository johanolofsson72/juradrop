# Spec interview — 053-dependency-engine-model-refresh

Mode: AUTO. Scope, models and deploy were decided by Johan at kickoff; the rest takes the recommended option.

## Q1 — Scope
**Q:** How deep does the upgrade go?
**A:** Everything, models included where needed (Johan, kickoff).

## Q2 — Release
**Q:** Is a release part of the work?
**A:** Yes: validate locally, deploy, then validate live (Johan, kickoff).

## Q3 — Pre-releases
**Q:** Are alphas and betas eligible?
**A (auto):** No, latest stable only.

## Q4 — Blocked packages
**Q:** What if a peer range blocks the latest major?
**A (auto):** Take the newest version the range allows and record the blocker. No forced peers.

## Q5 — Model choice
**Q:** What justifies replacing a model?
**A (auto):** Better output on the app's own prompts and fixtures, at a size and speed the tier can carry.

## Q6 — Hardware floor
**Q:** Which Mac must the default tier suit?
**A (auto):** An Apple Silicon Mac with 8 GB memory.

## Q7 — Existing users
**Q:** What happens to a user whose default model changes?
**A (auto):** The existing missing-model path downloads the new one. The release notes say so and give the size.

## Q8 — Old model files
**Q:** Are they removed?
**A (auto):** No. They may belong to the user's own Ollama.

## Q9 — Error states
**Q:** Any new user-visible errors?
**A (auto):** None. Existing Swedish messages cover missing engine, failed download and full disk.

## Q10 — Loading and empty states
**Q:** Do they change?
**A (auto):** Only the stated download size.

## Q11 — Privacy
**Q:** Any new outbound traffic?
**A (auto):** None. The engine still binds to loopback and pulls only the pinned models.

## Q12 — Supply chain
**Q:** How is the engine archive trusted?
**A (auto):** A pinned version and SHA-256, matched against the digest GitHub publishes. Upstream's signatures stay on the helper files.

## Q13 — Untrusted documents
**Q:** Do the parser majors change limits or error mapping?
**A (auto):** They must not. The existing destructive and integration tests hold unchanged.

## Q14 — Visual
**Q:** Is any visual change accepted?
**A (auto):** No. Screenshots before and after must match apart from text rendering noise.

## Q15 — Settings compatibility
**Q:** Does the settings file format change?
**A (auto):** No. It stores the tier name, not the model id.

## Q16 — Rollback
**Q:** What if the live release is broken?
**A (auto):** Fix forward with a new version, per the deployment runbook.

## Q17 — Non-goals
**Q:** What is left out?
**A (auto):** New features, the pipeline v2 migration and register row 049.
