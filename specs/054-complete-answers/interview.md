# Spec interview — 054-complete-answers

Mode: AUTO.

## Q1 — Scope
**Q:** Which zones?
**A (auto):** All twelve. The cut-off check sits in the shared engine client.

## Q2 — Trigger
**Q:** What counts as incomplete?
**A (auto):** `done_reason` is `length`, or the engine refuses the prompt as longer than the context.

## Q3 — Data shape
**Q:** Does the output format change?
**A (auto):** No. Parts are joined as before.

## Q4 — Section size, whole-text zones
**Q:** How large?
**A (auto):** 8,000 characters. Measured: 36 of 36 paragraphs back, 2,493 tokens in and 1,801 out.

## Q5 — Section size, other zones
**Q:** How large?
**A (auto):** 16,000 characters, which leaves about 2,500 tokens for the answer.

## Q6 — Section count
**Q:** What replaces the cap of 12?
**A (auto):** 48, a safety limit. The 288,000-character extraction limit is what a user can meet.

## Q7 — Splitting
**Q:** Where is a section split?
**A (auto):** Near the middle: paragraph, then sentence, then whitespace, as in the first split.

## Q8 — Smallest section
**Q:** When does splitting stop?
**A (auto):** Below 1,000 characters. After that the job fails.

## Q9 — Error state
**Q:** Is a partial file ever written?
**A (auto):** No. The job is all or nothing, as in spec 038.

## Q10 — Error text
**Q:** New message or the old one?
**A (auto):** A new one. "AI-motorn svarade inte" would be untrue.

## Q11 — Loading state
**Q:** What does progress show after a split?
**A (auto):** "Bearbetar del i av n" with the new n.

## Q12 — Empty state
**Q:** What about an empty answer?
**A (auto):** Unchanged: an error.

## Q13 — Cancel
**Q:** Does Avbryt work during the extra passes?
**A (auto):** Yes, they use the same cancel path.

## Q14 — Combine step
**Q:** Can the combine pass be cut off?
**A (auto):** Its input is limited to 16,000 characters. If it is still cut off the job fails.

## Q15 — Generera
**Q:** Is its input split?
**A (auto):** No, it is an instruction. A cut-off answer fails.

## Q16 — Older engines
**Q:** What if the user runs an older Ollama?
**A (auto):** `truncate: false` and `shift: false` are sent; unknown fields are ignored.

## Q17 — Privacy
**Q:** Any new traffic or logging?
**A (auto):** None.

## Q18 — Non-goals
**Q:** What is left out?
**A (auto):** Findings F007–F009 and F011–F016, and larger context windows.
