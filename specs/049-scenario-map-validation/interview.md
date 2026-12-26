# Spec interview — 049-scenario-map-validation

Mode: AUTO. Q1 and Q2 were answered by Johan; the rest takes the recommended option.

## Q1 — External side effects: Ollama
**Q:** May Ollama.app be stopped for the rows that need port 11434?
**A:** Yes, quit and restart it (Johan).

## Q2 — External side effects: input devices
**Q:** May the run move the real pointer for file drops?
**A:** Yes, go ahead now (Johan).

## Q3 — Scope
**Q:** Which rows are in scope?
**A (auto):** The 74 rows that are `◐` or `☐`. Rows already `✓` are not re-run, except where a fix touches them.

## Q4 — Definition of validated
**Q:** What earns `✓`?
**A (auto):** The outcome observed in the real app bundle, by assertion on the accessibility tree, the written file or the process table.

## Q5 — Simulated parts
**Q:** What may be fake?
**A (auto):** Only what sits outside the app: Ollama endpoint, network path, disk, update server.

## Q6 — Model-dependent rows
**Q:** Is a canned response enough for rows about model behaviour?
**A (auto):** No. Prompt injection, Generera and entity extraction run against the pinned Smart model.

## Q7 — Data isolation
**Q:** How is the developer's data protected?
**A (auto):** The app runs with its own temporary home. The real app data folder is hashed before and after.

## Q8 — Document content
**Q:** Which documents are used?
**A (auto):** Synthetic text written for the suite. No real case material.

## Q9 — Bugs found
**Q:** Fix or record?
**A (auto):** Fix when smaller than recording it, with a regression test. Otherwise `scripts/finding.sh`.

## Q10 — Wrong expectations
**Q:** What if the map describes something that was never built or was changed on purpose?
**A (auto):** Correct the row against the owning spec and say so in the history. Never silently.

## Q11 — Error state
**Q:** What must an error row show?
**A (auto):** The specific Swedish text in the window. A log line is not enough.

## Q12 — Loading state
**Q:** What must a loading row show?
**A (auto):** The progress text while the work runs, and that it goes away afterwards.

## Q13 — Empty state
**Q:** What counts for the empty rows?
**A (auto):** A written result or a specific message that says nothing was found. Not a blank file.

## Q14 — Timeouts
**Q:** Are long timeouts (90 s stall, 180 s generate) shortened for the test?
**A (auto):** No. The shipped value is what is being validated.

## Q15 — Updater build
**Q:** How is the updater reached without a GitHub release?
**A (auto):** Config overlay with a localhost endpoint and a throwaway signing key, on a copy of the app outside the repo.

## Q16 — Repeatability
**Q:** Is this a one-off or a suite?
**A (auto):** A suite in `tests/live/`, run by hand. Not in the default gates and not in CI.

## Q17 — Register
**Q:** When is 049 ticked?
**A (auto):** When every open row has a round-4 result. A row that cannot be observed here keeps its status and names why.
