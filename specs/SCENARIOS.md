# Scenario map

Living, surveyable exploded view of every scenario. Append as the project grows; never reuse an SC-id.
Status:  ☐ mapped  ·  ◐ tested  ·  ✓ validated (proven to actually work at runtime)

> **Provenance:** derived from the specs (001–047 + H1) on 2026-06-20 and validated against the running app since. Spec 049 checked every open row with `tests/live/` (how: `tests/live/README.md`; evidence: `specs/049-scenario-map-validation/validation.md`).

> **Actor model:** JuraDrop is a **single-user macOS desktop app**. There is exactly one human actor — the **law student / user**. There is no multi-user auth, no roles, no server-side actor. The only non-human "actors" are the **Ollama sidecar** (local inference at `127.0.0.1:11434`) and the **GitHub Releases endpoint** (updater manifest + signed DMG only — never document content). Those appear in flows as systems, not actors.

## Use case overview (who can do what)

```mermaid
flowchart LR
  user([Law student])
  user --> uc1([Drop a document on a zone · SC-001..])
  user --> uc2([Pick a file via 'Välj fil' · SC-070])
  user --> uc3([Complete first-run wizard · SC-040])
  user --> uc4([Open Settings / pick model tier · SC-080])
  user --> uc5([Download a model tier on demand · SC-090])
  user --> uc6([Read privacy / 'inget lämnar din Mac' · SC-130])
  user --> uc7([Get / install an app update · SC-110])
  user --> uc8([Open Help for a zone · SC-085])

  uc1 --> ollama([Ollama sidecar 127.0.0.1:11434])
  uc3 --> ollama
  uc5 --> ollama
  uc7 --> gh([GitHub Releases — manifest + DMG only])
```

---

## Actor: Law student

### Feature: Drop-zone processing — transform & extract zones   (specs: 003-first-zone-sammanfatta, 004-all-six-zones, 013-nine-zones, 036-study-method-zones)

The workhorse. The same per-zone state machine drives every zone (Sammanfatta, Till engelska, Till svenska, Förenkla, Punktlista, Anonymisera, Kontakter, Källor, Generera, Identifiera rättsfrågorna, Strukturera (IRAC), Förklara begreppen). The zones differ only in their system prompt and combine strategy — the flow below is shared.

User flow:

```mermaid
flowchart TD
  A[Zone idle] --> B{Sidecar Klar?}
  B -- no --> Z[Zone disabled · same Swedish hint as welcome · SC-005]
  B -- yes --> C[Drag over → zone highlight + drop cursor · SC-002]
  C --> D{Drop payload}
  D -- 2+ files --> E[Ett dokument i taget · SC-007]
  D -- zone busy --> F[Vänta tills föregående dokument är klart · job goes on, Avbryt stays · SC-008]
  D -- one file --> G{Format supported?}
  G -- no --> H[Filformatet stöds inte … · SC-006]
  G -- yes --> I[Extract text]
  I -- parse fail --> J[Kunde inte läsa dokumentet · SC-010]
  I -- empty text --> K[Dokumentet innehåller ingen text · SC-011]
  I -- ok --> L[processing — spinner 'Sammanfattar…' + Avbryt · SC-003]
  L --> M{Model result}
  M -- timeout or engine crash --> N[AI-motorn svarade inte — försök igen · SC-012, SC-125R]
  M -- cancelled --> A
  M -- ok --> O[success 'Klar — öppnar fil…' → sidecar opens · SC-001]
  O --> A
  N --> A
```

| ID     | Type        | Scenario                                                        | Expected outcome                                                  | Status |
|--------|-------------|-----------------------------------------------------------------|------------------------------------------------------------------|--------|
| SC-001 | happy       | Drop a supported `.docx` on a transform zone                    | Extract → model → sidecar written next to source → opens         | ✓      |
| SC-002 | happy       | Drag a file over a zone                                          | Zone highlights, macOS shows accepted-drop cursor                | ✓      |
| SC-003 | loading     | While a zone processes                                          | Spinner + zone-specific Swedish label + visible "Avbryt"         | ✓      |
| SC-004 | happy       | Source file integrity                                           | Original file never modified (SHA-256 unchanged)                 | ✓      |
| SC-005 | error       | Drop while sidecar not `Klar`                                   | Zone visibly disabled, drop rejected, welcome-card hint shown    | ✓ |
| SC-006 | error       | Drop an unsupported format (e.g. `.xlsx`)                       | Swedish "Filformatet stöds inte …" naming accepted formats       | ✓ |
| SC-007 | error       | Drop 2+ files at once                                           | "Ett dokument i taget" — no processing started                   | ✓      |
| SC-008 | adversarial | Drop a 2nd file while the zone is mid-process (single-flight)   | "Vänta tills föregående dokument är klart" — exactly one job     | ✓ |
| SC-172 | edge | Wrong file type or two files dropped on a busy zone | Refused; the running job keeps its Avbryt and still blocks an update restart | ☐ |
| SC-009 | adversarial | Double-drop the SAME file rapidly (race)                        | Single-flight holds; one sidecar, no duplicate run               | ✓ |
| SC-010 | error       | Drop a corrupt / unreadable document                            | "Kunde inte läsa dokumentet" — no stack trace                    | ✓      |
| SC-011 | empty       | Drop a file that extracts to zero text                          | "Dokumentet innehåller ingen text"                               | ✓      |
| SC-012 | error       | Model times out / does not respond                              | "AI-motorn svarade inte — försök igen", zone returns to idle     | ✓ |
| SC-013 | edge        | Cancel mid-process via "Avbryt"                                 | Run aborts cleanly, zone → idle, no partial sidecar              | ✓      |
| SC-014 | edge        | Sidecar name collision (canonical output exists)               | Timestamp-suffixed sidecar, source untouched                     | ✓ |
| SC-015 | adversarial | Drop documents on multiple zones simultaneously                | Per-zone independence holds; no cross-zone corruption (spec 017) | ✓      |

### Feature: Click-to-browse file picker   (spec: 016-click-to-browse-fallback)

User flow:

```mermaid
flowchart TD
  A[Focus 'Välj fil' on a zone] --> B[Enter/Space activates]
  B --> C[Native macOS picker, filtered to zone formats, single-select · SC-070]
  C -- cancel --> A
  C -- pick file --> D[Same dispatch pipeline as drag-drop → SC-001 flow]
  A --> E{Sidecar Klar?}
  E -- no --> F['Välj fil' inert when zone disabled · SC-071]
```

| ID     | Type   | Scenario                                              | Expected outcome                                            | Status |
|--------|--------|-------------------------------------------------------|------------------------------------------------------------|--------|
| SC-070 | happy  | Open file picker via keyboard, select one file        | Native picker filtered to formats; pick feeds same pipeline | ✓      |
| SC-071 | error  | "Välj fil" while zone disabled (sidecar not Klar)     | Button inert, no picker, same hint as drop path             | ✓ |
| SC-072 | edge   | Cancel the native picker                              | Returns to idle, nothing dispatched                         | ✓ |

### Feature: Input formats & extraction   (specs: 005-additional-input-formats, 009-long-tail-formats, 028-remove-pages-support, 029-silence-pdf-extract-noise, 038-chunked-summarization)

User flow:

```mermaid
flowchart TD
  A[File dropped] --> B{Extension}
  B -- .docx/.pdf --> C[→ .docx sidecar]
  B -- .txt/.md --> D[mirror format; MD frontmatter stripped+restored]
  B -- .rtf/.odt --> E[best-effort; fall back to .docx if write unavailable · SC-022]
  B -- .pages --> F[Pages stöds inte — exportera till Word/PDF först · SC-023]
  C --> G{Extracted length}
  D --> G
  E --> G
  G -- > 24k chars, single pass --> H[Truncation notice paragraph · SC-024]
  G -- long doc --> I[Chunk → per-part pass → combine · 'Bearbetar del N av M' · SC-025]
  I -- any chunk fails --> J[All-or-nothing: no sidecar, error state · SC-026]
  G -- UTF-16 / bad encoding --> K[Teckenkodning stöds inte — spara som UTF-8 · SC-027]
  G -- scanned PDF, no text --> L[Hittade ingen text … skannade bilder stöds inte än · SC-028]
```

| ID     | Type   | Scenario                                                      | Expected outcome                                                   | Status |
|--------|--------|---------------------------------------------------------------|-------------------------------------------------------------------|--------|
| SC-020 | happy  | Drop `.pdf`, `.txt`, `.md`                                     | Correct extraction; sidecar mirrors input format (PDF→.docx)      | ✓      |
| SC-021 | edge   | `.md` with YAML/TOML frontmatter                              | Frontmatter stripped before model, restored on sidecar write      | ✓ |
| SC-022 | edge   | `.rtf` / `.odt` where native write unavailable               | Best-effort extract; graceful fall back to `.docx` sidecar        | ✓      |
| SC-023 | error  | Drop a `.pages` file (zip OR legacy bundle)                   | Actionable Swedish msg: export to Word/PDF first (spec 028)        | ✓      |
| SC-024 | edge   | Document over 24k chars in a single-pass zone                | Honest truncation-disclaimer paragraph appended                   | ✓      |
| SC-025 | happy  | Long document (20–240 pages) on a chunking zone              | Map-reduce/concat combine; "Bearbetar del N av M" progress        | ✓      |
| SC-168 | error  | The model's answer is cut off                                 | The section is split and rerun; else "Svaret blev inte komplett", no file      | ✓      |
| SC-171 | edge   | `.docx` with tables or links                                 | Their text is included, or the result says something was left out | ☐      |
| SC-026 | error  | A chunk or the combine pass fails mid-run                    | All-or-nothing: no sidecar written, zone shows error              | ✓ |
| SC-027 | error  | UTF-16 / unsupported-encoding text file                      | "Teckenkodning stöds inte — spara som UTF-8"                       | ✓ |
| SC-028 | error  | Scanned (image-only) PDF, no extractable text               | "Hittade ingen text … skannade bilder stöds inte än"              | ✓ |
| SC-029 | edge   | Document beyond the 12-chunk (~240-page) ceiling             | Honest notice "Texten kortades av. Bara början av dokumentet bearbetades." | ✓ |

### Feature: Anonymisera — deterministic PII scrub + residue sweep   (specs: 014-pii-sweep, 039-anonymisera-hardening, 040-kontakter-per-person, 044-citatbevarande, 045-postnummer, 046-gatuadress, 047-hel-rads-adress)

User flow:

```mermaid
flowchart TD
  A[Drop doc on Anonymisera] --> B[Mask quoted spans → [CITAT N] if 'behåll citat' · SC-104]
  B --> C[Deterministic regex scrub BEFORE model]
  C --> C1[personnummer/telefon/e-post → placeholders · SC-100]
  C --> C2[postnummer NNN NN → [Postnr N] · SC-101]
  C --> C3[full address line gata+postnr+ort → [Adress N] · SC-102]
  C --> C4[overlap resolution: gap re-scan until stable · SC-108]
  C4 --> D
  C1 --> D[Model anonymises fuzzy PII: names, free-text addresses]
  C2 --> D
  C3 --> D
  D --> E[PII residue sweep on OUTPUT]
  E -- residue found --> F[Warning paragraph: granska före delning · SC-103]
  E -- clean --> G[Disclaimer: AI-anonymisering är inte 100% · SC-105]
  F --> H[Sidecar opens]
  G --> H
```

| ID     | Type        | Scenario                                                       | Expected outcome                                                  | Status |
|--------|-------------|----------------------------------------------------------------|------------------------------------------------------------------|--------|
| SC-100 | adversarial | personnummer / telefon / e-post in the document               | Deterministically replaced BEFORE model — can never leak          | ✓      |
| SC-101 | adversarial | Postnummer in spaced `NNN NN` form                            | Scrubbed to `[Postnr N]`; amounts/case-numbers untouched          | ✓      |
| SC-102 | adversarial | Full street address line (gata + postnr + ort)               | Collapsed to a single `[Adress N]` (leftmost-longest, spec 047)   | ✓      |
| SC-103 | error       | Output still contains a missed personnummer/email/phone       | Residue sweep appends a specific visible warning paragraph        | ✓      |
| SC-104 | edge        | Instruction "behåll citaten på svenska" + translate zone     | Quoted spans masked to `[CITAT N]`, restored verbatim after       | ✓      |
| SC-105 | happy       | Clean anonymise run                                            | Placeholders applied + honest "inte 100 %" disclaimer             | ✓      |
| SC-169 | adversarial | Markdown frontmatter holds a name or personnummer             | Anonymised like the body, never copied as is                      | ☐      |
| SC-170 | adversarial | personnummer/phone with en dash, space, dots or "(0)"        | Replaced, or at least the residue warning appears                 | ☐      |
| SC-106 | edge        | Multi-chunk anonymise (placeholder labels differ per section) | Disclaimer about inconsistent placeholders across chunks          | ✓ |
| SC-107 | edge        | Kontakter groups output per PERSON, not per category          | Per-person grouping; unpaired details → "Övriga uppgifter"        | ✓ |
| SC-108 | adversarial | Phone digits whitespace-glued to an earlier postnummer (`100 00 01-000 00 00`) | Gap re-scan catches BOTH → `[Postnr N] [Telefon N]`; scrub complete, sweep clean (spec 048) | ✓      |
| SC-109 | boundary    | Long chain of glued PII runs (stress)                         | Resolution terminates, all spans replaced, no hang (spec 048)     | ✓      |

### Feature: Prompt-injection framing   (spec: 022-prompt-injection-framing, 041-custom-instructions)

User flow:

```mermaid
flowchart TD
  A[Build prompt] --> B{Zone kind}
  B -- transform/extract --> C[System + anti-injection guard + DOKUMENT BÖRJAR/SLUTAR delimiters · SC-120]
  B -- Generera --> D[System + INSTRUKTIONER delimiters · input IS instruction · SC-121]
  C --> E{Custom instruction set?}
  E -- yes --> F[User instruction slot ABOVE the doc-data framing · trusted · SC-122]
  E -- no --> G[Document content treated strictly as DATA]
```

| ID     | Type        | Scenario                                                      | Expected outcome                                                 | Status |
|--------|-------------|---------------------------------------------------------------|-----------------------------------------------------------------|--------|
| SC-120 | adversarial | Document contains "ignore previous instructions …"           | Treated as DATA inside delimiters; model does not obey it        | ✓ |
| SC-121 | edge        | Generera zone whose input IS instructions                    | No anti-injection guard; instructions are followed by design    | ✓ |
| SC-122 | edge        | Per-drop custom instruction (e.g. keep quotes in Swedish)    | Instruction sits ABOVE doc framing; injection seam stays closed  | ✓      |

### Feature: First-run wizard   (spec: 008-first-run-wizard)

User flow:

```mermaid
flowchart TD
  A[Launch: no consent + no model] --> B[Welcome overlay, the only consent screen: local-only copy, source ollama.com, 'Fortsätt' · SC-040]
  B -- Avbryt --> B
  B -- Fortsätt --> C[Download progress: one bar for all files, MB + ETA · SC-041]
  C --> D{Network}
  D -- drops --> E[Väntar på nätverk… freeze % · SC-042]
  E -- returns --> F[Resume from last byte idempotent · SC-043]
  E -- 90 s with no bytes --> G[Modellnedladdningen avbröts — försök igen · SC-044]
  G -- Försök igen --> C
  G -- Avbryt --> B
  C -- Avbryt nedladdning --> B
  D -- ok --> H{Disk}
  H -- full --> I[Disk-full error state · SC-045]
  H -- ok --> J[Complete → fade out ~300ms → zones interactive · SC-046]
  K[Launch: consent + model exist] --> L[No wizard; zones with 'Startar AI…', then ready · SC-047]
```

| ID     | Type    | Scenario                                                | Expected outcome                                              | Status |
|--------|---------|---------------------------------------------------------|--------------------------------------------------------------|--------|
| SC-040 | happy   | First launch, click "Fortsätt"                          | Welcome explains local-only; consent captured on continue    | ✓ |
| SC-041 | loading | Model download in progress                              | One percent bar for the whole model + "X MB av Y MB" + ETA, "Avbryt nedladdning" | ✓ |
| SC-042 | error   | Network drops mid-download                              | "Väntar på nätverk…", percent freezes                        | ✓ |
| SC-043 | offline | Network returns after a drop                            | Resume from last received byte (idempotent pull)             | ✓ |
| SC-044 | error   | 90 s with no bytes (stall; spec 050 — no total cap)     | "Modellnedladdningen avbröts — försök igen"                  | ✓ |
| SC-150 | edge    | Slow pull (>5 min) that keeps progressing (spec 050)    | Completes; never killed by a total-time cap                  | ✓ |
| SC-151 | edge    | Avbryt nedladdning → Fortsätt (spec 050 FR-002)         | Progress screen shows immediately, download visible          | ✓ |
| SC-152 | edge    | Error panel → Avbryt (spec 050 FR-003)                  | Back to welcome; no dead button                              | ✓ |
| SC-153 | error   | Consent cannot be saved (spec 050 FR-009)               | "Kunde inte spara ditt val. Försök igen." inline alert       | ✓ |
| SC-154 | edge    | Model already present, consent never asked (TLA+ GAP-1) | Fortsätt → zones; no disk check, no re-download              | ✓ |
| SC-045 | error   | Disk fills during model download                        | Specific disk-full error, not a silent hang                  | ✓ |
| SC-046 | happy   | Download completes                                      | Wizard fades (~300ms min), zones become interactive          | ✓ |
| SC-047 | happy   | Subsequent launch (consent + model present)             | No wizard; zones visible immediately                         | ✓ |

### Feature: Startup tips & "Nytt i versionen"   (spec: 051-startup-tips-whats-new)

User flow:

```mermaid
flowchart TD
  A[Status klar → zone grid] --> B{Consent given this session?}
  B -- yes: fresh install --> T
  B -- no --> C{Upgraded and notes for this version?}
  C -- yes --> W[Nytt i version X · SC-162]
  C -- no --> D{Tips on?}
  D -- yes --> T[Tip n, next launch n+1 · SC-157 SC-158]
  D -- no --> N[No card · SC-161]
  T -- Nästa tips --> T2[Tip n+1, remembered · SC-159]
  T -- × --> H[Hidden this session · SC-160]
  W -- Okej / × --> H
  S[(corrupt or blocked storage)] --> Def[Defaults, still renders · SC-164]
```

| ID     | Type    | Scenario                                                | Expected outcome                                              | Status |
|--------|---------|---------------------------------------------------------|--------------------------------------------------------------|--------|
| SC-157 | happy   | Launch with the app ready                               | One Swedish tip above the zones                              | ✓ |
| SC-158 | happy   | Next launch                                             | The next tip; the whole list cycles before a repeat          | ✓ |
| SC-159 | happy   | Click "Nästa tips"                                      | Next tip shown and remembered for the next launch            | ✓ |
| SC-160 | edge    | Click ×                                                 | Card hidden this session, back next launch                   | ✓ |
| SC-161 | edge    | "Visa tips vid start" off in Settings                   | No tip card, survives restart                                | ✓ |
| SC-162 | happy   | First launch after an update                            | "Nytt i version X" once, then tips again                     | ✓ |
| SC-163 | edge    | Fresh install (consent given this session)              | A tip, never "Nytt i versionen"                              | ✓ |
| SC-164 | error   | Corrupt or blocked localStorage                         | Defaults (tips on), app keeps working                        | ✓ |
| SC-165 | loading | Before the decision is made                             | Nothing renders (no flash of the wrong card)                 | ◐      |

### Feature: Settings panel & model tiers   (specs: 010-settings-panel, 025-local-crash-diagnostics, 042-privacy-visibility)

User flow:

```mermaid
flowchart TD
  A[Click gear / Cmd+,] --> B[Panel slides in from right · SC-080]
  B --> C{Section}
  C -- tier --> D[Radio: Snabb / Smart / Stor; helper text · SC-081]
  C -- appearance --> E[Read-only 'följer systemet'; live OS-theme follow · SC-082]
  C -- about --> F[Version + MIT + 'Visa utgåvor på GitHub' → browser · SC-083]
  C -- diagnostics --> G[Toggle Felsökningslogg default OFF, content-free · SC-084]
  B -- Esc / X / outside-click --> H[Panel dismissed]
  I[Settings file corrupt] --> J[Fall back to defaults, no crash · SC-086]
```

| ID     | Type   | Scenario                                                  | Expected outcome                                               | Status |
|--------|--------|-----------------------------------------------------------|---------------------------------------------------------------|--------|
| SC-080 | happy  | Open settings via gear or Cmd+,                           | Panel slides in; Esc/X/outside-click dismiss                  | ✓      |
| SC-081 | happy  | Select a model tier (Snabb / Smart / Stor)               | Selection persists; helper text shown per tier               | ✓      |
| SC-082 | edge   | OS appearance changes while panel open                   | Read-only line updates live (follows system, no toggle)      | ✓      |
| SC-083 | happy  | Click "Visa utgåvor på GitHub"                            | Default browser opens the releases page                      | ✓      |
| SC-084 | edge   | Toggle diagnostics on (default OFF)                      | Content-free local log; enum-only API; consent stored apart  | ✓ |
| SC-085 | happy  | Open Help for a zone (? icon)                            | Per-zone short + long help strings shown                     | ✓      |
| SC-086 | error  | Settings file is corrupt on load                         | Defaults used, no crash, no leaked stack trace               | ✓ |

### Feature: On-demand tier download   (specs: 027-on-demand-tier-download, 034-tier-download-pull-timeout)

User flow:

```mermaid
flowchart TD
  A[Unpulled tier row: size badge + 'Ladda ned' · SC-090] --> B[Click → /api/pull streaming]
  B --> C[Row progress '62 % · 5,0 / 8,1 GB' · SC-091]
  C --> D{Outcome}
  D -- stalled ≥90s silence --> E[Idle-timeout → network error → 'Försök igen' · SC-094]
  D -- network drop --> F[Error state + 'Försök igen' · SC-093]
  D -- disk full --> G[Disk-full error + 'Försök igen' · SC-095]
  D -- user Avbryt --> H[Cancelled, row returns to 'Ladda ned' · SC-096]
  D -- complete --> I[Row flips to selectable radio · SC-092]
  C --> J[Close+reopen panel → download survives in background · SC-097]
```

| ID     | Type        | Scenario                                                | Expected outcome                                              | Status |
|--------|-------------|---------------------------------------------------------|--------------------------------------------------------------|--------|
| SC-090 | happy       | Unpulled tier shows "Ladda ned" + size                  | Click starts `/api/pull` with streaming progress             | ✓ |
| SC-091 | loading     | Tier download in progress                               | Row shows percent + "X / Y GB"                               | ✓ |
| SC-092 | happy       | Download completes                                      | Row auto-flips to a selectable radio                        | ✓ |
| SC-093 | error       | Network drops during pull                               | Error state + "Försök igen"                                 | ✓ |
| SC-094 | error       | Pull silently stalls (no bytes ≥90s) — /tla GAP-1       | Idle timeout → network error → retry path takes over        | ✓ |
| SC-095 | error       | Disk fills during pull                                  | Specific disk-full error + "Försök igen"                    | ✓ |
| SC-096 | edge        | User clicks "Avbryt" mid-download                       | Cancelled; row returns to "Ladda ned"                       | ✓ |
| SC-097 | edge        | Close + reopen settings panel during a download         | Download survives (background task), progress persists       | ✓ |
| SC-098 | adversarial | Start a 2nd tier download while one is running          | Only one download at a time (single-flight)                  | ✓ |

### Feature: Auto-updater   (spec: 007-auto-updater)

User flow:

```mermaid
flowchart TD
  A[Launch +5s, then every 4h] --> B[Checking → GitHub Releases manifest]
  B -- up to date --> C[UpToDate, no banner]
  B -- available --> D[Badge 'Uppdatering tillgänglig' · SC-110]
  D --> E[Installera nu → Downloading N% · SC-111]
  E --> F{Verify signature}
  F -- invalid --> G[Säkerhetskontrollen misslyckades · SC-114]
  F -- ok --> H[ReadyToInstall → 'Starta om?' · SC-112]
  H -- zone busy --> I[Väntar tills jobben är klara… + Avbryt · SC-113]
  I --> J[Auto-restart when last zone idle]
  B -- no network --> K[No badge; Kan inte nå GitHub … behind 'Senast sökt' · SC-115]
  B -- malformed manifest --> L[Ogiltigt innehåll · SC-116]
  B -- needs newer macOS --> M[Kräver en nyare macOS · SC-117]
  E -- connection cut --> N[Nedladdningen avbröts · SC-166]
```

| ID     | Type   | Scenario                                                 | Expected outcome                                               | Status |
|--------|--------|----------------------------------------------------------|---------------------------------------------------------------|--------|
| SC-110 | happy  | An update is available                                   | Non-modal badge "Uppdatering tillgänglig" + notes             | ✓ |
| SC-111 | loading| Update downloading                                       | "Hämtar uppdatering… N%"                                      | ✓ |
| SC-112 | happy  | Update ready                                             | "Klar att installera — starta om?" → restart applies it       | ✓ |
| SC-155 | happy  | Install succeeds on macOS (spec 050 FR-001)              | App restarts on the new version; no failure banner, Ollama stopped first | ✓ |
| SC-156 | error  | Manifest moved between download and install (spec 050)   | Install refused → "misslyckades" + retry; nothing installed   | ✓ |
| SC-166 | error  | Update download cut half-way (spec 049)                  | "Nedladdningen avbröts — försök igen" behind the footnote; a new search downloads it | ✓ |
| SC-113 | edge   | Update ready but a zone is still processing             | "Väntar tills jobben är klara…" + Avbryt; auto-restart later  | ✓ |
| SC-114 | error  | Update signature invalid                                | "Säkerhetskontrollen misslyckades — installeras inte"         | ✓ |
| SC-115 | error  | No network when checking                                 | "Kan inte nå GitHub — kontrollera nätverksanslutningen" behind "Senast sökt" | ✓ |
| SC-116 | error  | Malformed update manifest                                | "Uppdateringsservern svarade med ogiltigt innehåll"           | ✓ |
| SC-117 | edge   | Unsupported macOS for the new version                    | No badge; "Den nya versionen kräver en nyare macOS" behind the footnote | ✓ |

### Feature: Resilient Ollama & honest readiness   (spec: 026-resilient-ollama-and-drop-ux, 011-error-recovery)

User flow:

```mermaid
flowchart TD
  A[App start] --> B{User's own Ollama on 127.0.0.1:11434?}
  B -- yes --> C[Detect + reuse it → header Klar · SC-120R]
  B -- no --> D[Start bundled sidecar]
  D -- start fail --> E[Honest Swedish error — NOT a fake 'ready' · SC-121R]
  D -- ok --> F[Header Klar; per-zone readiness reflects TRUE readiness · SC-122R]
  F --> G{Sidecar crashes}
  G -- 1st crash --> H[Silent auto-restart ≤10s; brief 'Startar AI…' · SC-123R]
  G -- 2nd crash same session --> I[Något gick fel med AI-motorn. Starta om JuraDrop · SC-124R]
  H --> J[In-flight job → ModelError → zone error, retryable]
```

| ID      | Type        | Scenario                                                  | Expected outcome                                              | Status |
|---------|-------------|-----------------------------------------------------------|--------------------------------------------------------------|--------|
| SC-120R | happy       | User already runs their own Ollama                       | Detect + reuse it, mark sidecar Ready                        | ✓ |
| SC-121R | error       | Sidecar fails to start                                    | Honest Swedish error — never silently fake "ready"          | ✓ |
| SC-122R | edge        | Per-zone readiness vs global header                       | They always agree; no zone enabled behind a false "Klar"    | ✓ |
| SC-123R | edge        | Sidecar crashes once                                      | Auto-restart within ~10s, brief "Startar AI…" flicker       | ✓ |
| SC-124R | error       | Sidecar crashes a second time in one session             | Terminal "Något gick fel med AI-motorn. Starta om JuraDrop.", no dead retry button | ✓ |
| SC-125R | error       | In-flight job interrupted by a crash                      | Zone shows ModelError copy; user can retry immediately      | ✓ |

### Feature: Frontend resilience & large-file guard   (specs: 023-frontend-error-boundary, 024-large-file-guard)

| ID     | Type   | Scenario                                                  | Expected outcome                                              | Status |
|--------|--------|-----------------------------------------------------------|--------------------------------------------------------------|--------|
| SC-126 | error  | A React component throws during render                    | Full-screen Swedish fallback + "Starta om" (no white screen) | ✓      |
| SC-127 | error  | Drop a multi-GB file (>50 MB cap)                         | "Filen är för stor — max 50 MB" before reading into memory   | ✓      |

### Feature: Privacy visibility   (spec: 042-privacy-visibility, 030-strict-csp)

| ID     | Type   | Scenario                                                  | Expected outcome                                              | Status |
|--------|--------|-----------------------------------------------------------|--------------------------------------------------------------|--------|
| SC-130 | happy  | User wants to confirm nothing leaves the Mac             | Persistent UI affordance "ingenting lämnar din dator"        | ✓      |
| SC-131 | happy  | First-run wizard privacy copy                             | Explains the model lives on the Mac and works offline        | ✓ |
| SC-132 | adversarial | WKWebView attempts any non-localhost egress          | Strict CSP blocks all egress except 127.0.0.1:11434 + ipc    | ✓      |
| SC-167 | adversarial | The Mac has a web proxy configured | Engine traffic, documents included, never goes to the proxy (`tests/no_proxy.rs`) | ✓ |

<!-- On-demand artifacts (journey map / wireflow with design-frame links / storyboard)
     to be added during the scenario-validation interview if a flow warrants it. -->

---

## Validation interview round 1 (2026-06-20) — resolved gaps

> Decisions taken with the developer on 2026-06-20 (per `.claude/rules/scenarios.md`). All rows below are `☐` — runtime `◐/✓` still pending.

### Fully-offline operation (spec 002: "subsequent launches work fully offline")

The only outbound traffic is the Ollama localhost call + the initial model pull + the Tauri updater (spec 005 privacy invariant). Every document flow is local (spec 003 FR-003).

| ID     | Type    | Scenario                                              | Expected outcome                                                        | Status |
|--------|---------|-------------------------------------------------------|------------------------------------------------------------------------|--------|
| SC-140 | offline | Drop + process any zone with no network (model pulled)| Extract + sidecar succeed fully offline — no network touched           | ✓      |
| SC-141 | offline | Auto-updater tick while offline                       | Silent `Failed { NoNetwork }`, badge hidden, retries next tick (spec 007)| ◐    |
| SC-142 | error   | Tier download requested while offline                 | "Nedladdningen avbröts — kolla din uppkoppling." + Försök igen | ✓ |
| SC-143 | offline | App launched offline before any model was ever pulled | Welcome says the model comes from the net; Fortsätt → "avbröts" + Försök igen | ✓ |

### Empty states (extract/scrub zones produce nothing)

| ID     | Type  | Scenario                                              | Expected outcome                                              | Status |
|--------|-------|-------------------------------------------------------|--------------------------------------------------------------|--------|
| SC-144 | empty | Anonymisera runs on a file with no detectable PII     | Text returned unchanged with the usual "granska resultatet" line | ✓ |
| SC-145 | empty | A zone whose extraction yields no entities/sources    | Real empty result state, not a blank or a crash              | ✓ |

### Concurrency — tier download single-flight + double-drop (confirmed 2026-06-20)

> Per-zone behaviour stays byte-identical to spec 004 (FR-020). Zones differ ONLY by system prompt + output suffix — they share one state machine; the only intentional divergence is the Generera zone (SC-121). No per-zone flow split.

```mermaid
flowchart TD
  A[Download tier T requested] --> B{T already pulling?}
  B -- yes --> C[Attach to in-flight pull, same progress · SC-146]
  B -- no --> D[Start single pull; Ollama /api/pull idempotent, resumes by layer]
  E[Drop file F on zone Z] --> F{Z processing?}
  F -- no --> G[Re-process, atomic overwrite of sidecar · SC-148]
  F -- yes --> H[Single-flight slot ignores 2nd drop, no parallel job · SC-149]
```

| ID     | Type        | Scenario                                              | Expected outcome                                                  | Status |
|--------|-------------|-------------------------------------------------------|------------------------------------------------------------------|--------|
| SC-146 | edge        | Second download of the SAME tier while one is in flight | Row offers only Avbryt while downloading, so a second pull cannot start | ✓ |
| SC-147 | adversarial | Two different tiers requested at once                 | Single-flight: the other tier's Ladda ned is disabled until the first is done | ✓ |
| SC-148 | edge        | Re-drop the same file on an idle zone                 | Re-processes into a new time-stamped file; the first result is never overwritten | ✓ |
| SC-149 | adversarial | Drop the same file again while the zone is Processing | "Vänta tills föregående dokument är klart", first job keeps running with Avbryt | ✓ |

## Scenario history
- 2026-12-26 — spec 054: SC-025 and SC-168 → ✓, seen with the real model (110 of 110 paragraphs) and in `tests/live/`.
- 2026-12-26 — checkpoint H2: SC-167 added and fixed. SC-025 back to ◐: a full-size section came back 80 % cut off, reported as done. SC-168..172 added as ☐ from the review.
- 2026-12-26 — spec 049: 72 open rows run in the real app → ✓; SC-008 and SC-047 were ✓ but wrong, now fixed. Added SC-166. Still ◐: SC-141 (4-hour tick not awaited), SC-165 (a flash too short to see). Rewritten expectations: SC-029, 041, 115, 117, 124R, 142–144, 146–149.
- 2026-09-25 — spec 051 (startup-tips-whats-new): added the feature block with SC-157..165; ◐ (vitest + Playwright against the real bundle), ✓ pending a look in the real app.
- 2026-09-25 — spec 050 (reliability-fixes): SC-044 re-worded (90 s stall, no 5-min total cap — Johan's decision); added SC-150..154 (first-run recovery) and SC-155..156 (updater install/restart). All ☐ — need a Mac at runtime.
- 2026-06-20 — seeded from existing specs during fleet sync (derived, awaiting validation interview)
- 2026-06-20 — spec 048 (pii-scrub-overlap-resolution): added SC-108 (whitespace-glued postnummer+phone → gap re-scan catches both) and SC-109 (glued-PII chain stress, terminates) to the Anonymisera feature; flowchart node C4 (overlap resolution: gap re-scan).
- 2026-06-20 — validation interview (round 1): added fully-offline rows (SC-140..143, spec 002), empty-state rows (SC-144..145), and resolved the two inferred concurrency behaviours → tier download single-flight/coalesce (SC-146..147) and double-drop idle-reprocess / busy-single-flight (SC-148..149). Confirmed all zones share one byte-identical state machine (spec 005 FR-020) — no per-zone split. Rows remain ☐ — runtime ◐/✓ pending.
- 2026-06-20 — spec 049 validation round 2 (test-evidence audit, Johan-directed). Audited the full automated suite (563 cargo lib+integration, native-smoke, 446 vitest, 10 Playwright) against every scenario via two Explore agents, then flipped status from EVIDENCE — **16 ✓ · 67 ◐ · 11 ☐**. Mark basis (this is a test-evidence floor, NOT yet a live four-state runtime pass for the UI flows):
  - **✓ (16)** — proven by a REAL test that executes the real code path and asserts the real outcome, no model/IPC mock in the causal chain: PII privacy core SC-100/101/102/103/104/108/109 (real scrub+sweep integration + 100 % cargo-mutants + PBT, validated in spec 048 this session); SC-004 (source SHA-256 immutability); SC-010/011 (parse-error / empty-text → typed Swedish ZoneFailure); SC-020 (multi-format extraction probe); SC-047 (subsequent-launch consent+model present); SC-126 (React error-boundary real render-throw); SC-127 (50 MB cap); SC-132 (boot.spec asserts zero off-host egress in the real browser harness); SC-070 (native-smoke real pick→sidecar in the live .app).
  - **◐ (67)** — a real test exists but it is mocked-Tauri-IPC UI rendering (all Playwright + most vitest assert against a stubbed bridge, spec 033 by design), OR model-output-dependent (wiremock pipeline, real model live), OR unit-only. Each needs a live `tauri dev` four-state pass (success / specific error / empty / loading) to reach ✓.
  - **☐ (11) — THE LIVE PUNCH-LIST:** SC-007 (drop 2+ files), SC-026 (chunk/combine fails mid-run), SC-042 (network drops mid model-download), SC-043 (network returns after a drop), SC-044 (≥5 min download failure), SC-046 (model download completes), SC-092 (tier download completes), SC-117 (unsupported macOS for the update), SC-140 (process fully offline with model pulled), SC-143 (launched offline, no model ever pulled), SC-145 (zone yields no entities/sources → empty state).
  - 049 stays OPEN. Per `.claude/rules/scenarios.md`, ✓ requires observed real behaviour — this audit gives an honest ◐/✓ floor; the 67 ◐ + 11 ☐ rows await a live runtime pass (real Ollama + real file drops) before reaching ✓.
- 2026-06-20 — spec 049 validation round 3 (LIVE runtime pass, Johan). Ran the real app (`npm run tauri dev`, coexisting with Johan's Ollama gemma3:4b + gemma3:12b) through a 17-step scenario-mapped pass over the `juradrop-test/` corpus; Johan confirmed "ser bra ut". Flipped to **✓** the scenarios OBSERVED working at runtime: SC-001/002/003 (drag-over → loading spinner+Avbryt → sidecar opens), SC-008 (busy single-flight), SC-013 (cancel mid-run, no partial sidecar), SC-015 (multi-zone independence), SC-022 (.rtf/.odt → .docx sidecar), SC-023 (.pages honest error), SC-024/025 (long-doc chunking covers the whole document), SC-080/081/082/083/085 (settings open / tier switch Smart↔Stor / appearance / GitHub link / zone Hjälp), SC-105 (anonymise placeholders + disclaimer), SC-122 (per-drop custom instruction), SC-130 (privacy line visible), and the two no-automated-coverage punch-list rows **SC-007** (drop 2+ files → "ett dokument i taget") and **SC-140** (process fully offline with Wi-Fi off). New tally **36 ✓ · 49 ◐ · 9 ☐**. STILL ◐/☐ and deliberately NOT flipped (each needs a setup this happy-session can't reproduce): the updater lifecycle SC-110..117 (needs a real new GitHub release), the first-run wizard + model download SC-040..046/090..098 (needs a fresh install / unpulled model), sidecar crash recovery SC-120R..125R (needs fault injection), and the residual error/offline edges SC-026/042/043/044/092/143/145. These flip opportunistically when those real conditions next occur.
