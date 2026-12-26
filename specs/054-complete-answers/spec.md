# Spec 054 — complete-answers

**Track:** spec-only (bug fix; no new entity, state or transition). **Created:** 2026-12-26 · **Requested by:** Johan, from checkpoint H2 finding F010.

## Problem

A document over about 12,000 characters loses text when it is translated, simplified or anonymised, and the zone reports success. With the released settings (24,000-character sections, `num_ctx` 8192) the pinned model returned 20 of 105 paragraphs. Ollama answered `done_reason: "length"`, which the app never reads. The budget assumed 4 characters per token; Swedish prose measured 3.3 and text dense with numbers 1.35.

## Functional requirements

- **FR-001** A cut-off answer is never treated as a result.
- **FR-002** When an answer is cut off, or the engine refuses a section as too long, the section is split in two at a natural boundary and both halves are processed in order.
- **FR-003** A section that cannot be split further fails the whole job with a specific message. No file is written.
- **FR-004** Zones that return the whole text (Till engelska, Till svenska, Förenkla, Anonymisera) use sections of at most 8,000 characters; the other zones at most 16,000.
- **FR-005** Every document within the 288,000-character extraction limit is processed whole.
- **FR-006** `num_ctx` stays 8192, so memory use does not grow on 8 GB Macs.
- **FR-007** An older Ollama that the user runs must not shorten the input or slide the window silently.
- **FR-008** Engine traffic never goes through a proxy (checkpoint H2, shipped in the same release).

## Success criteria

- **SC-A** The real model returns every numbered paragraph of a three-section document, for ordinary and for dense text.
- **SC-B** Existing pipeline tests stay green with the new section sizes.

## Scenarios

SC-025, SC-029, SC-167, SC-168.

## Clarifications

### Session 2026-12-26

- Q: Raise `num_ctx` instead? → A: No. It costs memory and does not help dense text; splitting handles both.
- Q: What does the user see when a section cannot be completed? → A: "Svaret blev inte komplett. Försök igen med ett kortare dokument."
- Q: Do the other H2 findings go in? → A: No. They wait for Johan's review; this is a hotfix.
