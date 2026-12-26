# Validation evidence (2026-12-26)

Real `JuraDrop.app` 0.6.0 debug build with the fixes of this spec, driven by `tests/live/`.
"Stand-in" names what was not real in the run.

| Row | What was seen | Stand-in |
|---|---|---|
| SC-005 | zone says “Startar AI...”, dropped file ignored, nothing sent to the engine | fake engine |
| SC-006 | zone shows “Filformatet stöds inte — dra ett .docx, .pdf, .txt, .md, .rtf eller .odt”, no engine call, no file, back to idle | fake engine |
| SC-008 | second drop answered “Vänta tills föregående dokument är klart” | fake engine |
| SC-009 | two drops 60 ms apart: one engine call, one file (avtal.sammanfatta.txt) | fake engine |
| SC-012 | “AI-motorn svarade inte — försök igen” after 180 s of silence, no file, zone back to idle | fake engine |
| SC-014 | second run wrote avtal.sammanfatta.2026-12-26-092040.txt; avtal.sammanfatta.txt and the source are byte-identical | fake engine |
| SC-021 | frontmatter absent from the prompt and first in the .md result | fake engine |
| SC-026 | part 2 fails (call 2) and combine fails (call 4): error shown, no file written | fake engine |
| SC-027 | “Tecken-kodning stöds inte — spara filen som UTF-8 och försök igen”, no engine call | fake engine |
| SC-028 | “Hittade ingen text att läsa i PDF-filen — skannade bilder stöds inte än”, no engine call | fake engine |
| SC-029 | 12 parts processed, result says “# Texten kortades av. Bara början av dokumentet bearbetades.” | fake engine |
| SC-040 | welcome explains local-only; consent.json written only after Fortsätt | fake engine |
| SC-041 | two files, one bar: 16 % then 42 %, “2 443 MB av 5 817 MB”, “Avbryt nedladdning” shown | fake engine |
| SC-042 | “Väntar på nätverk…” with the bar frozen at 20 %, then back to downloading | fake engine |
| SC-043 | real 6 GB download cut at 3 %, resumed by itself from 3 % (123 MB more for the next 2 %) | none |
| SC-044 | error after 90 s of silence; Försök igen finished the download | fake engine |
| SC-045 | full before start: “Inte tillräckligt med diskutrymme. Frigör minst 8 GB.”. Full at 70 %: ['Inte tillräckligt med diskutrymme. Frigör minst 8 GB.', 'Kontrollera nätverket eller diskutrymmet och försök igen.'] | fake engine |
| SC-046 | wizard gone and zones ready 0.9 s after the last byte | fake engine |
| SC-047 | 4 s engine start: “Startar AI...” then zones, the welcome never shown | fake engine |
| SC-071 | “Välj fil” is disabled while the zone says “Startar AI...” | fake engine |
| SC-072 | native picker cancelled: zone idle, no engine call | fake engine |
| SC-084 | off: nothing logged. On: ['consent.json', 'diagnostics.log'] hold the event tag, no text or file name | fake engine |
| SC-086 | half a settings.json: starts on Smart, nothing technical shown, next choice saves | fake engine |
| SC-090 | “Inte nedladdad — ~4.3 GB” + Ladda ned starts one /api/pull | fake engine |
| SC-091 | row shows “50 % · 2,0 GB / 4,0 GB” | fake engine |
| SC-092 | row turned into a radio button by itself | fake engine |
| SC-093 | “Nedladdningen avbröts — kolla din uppkoppling.” after 1 s; Försök igen finished it | fake engine |
| SC-094 | “Nedladdningen avbröts — kolla din uppkoppling.” after 90 s; Försök igen finished it | fake engine |
| SC-095 | “Det finns inte plats på disken för modellen.” after 1 s; Försök igen finished it | fake engine |
| SC-096 | row back to “Inte nedladdad — ~4.3 GB” with Ladda ned | fake engine |
| SC-097 | closed and reopened at 50 %: still 50 %, still one pull | fake engine |
| SC-098 | Ladda ned for Stor is disabled while Snabb downloads | fake engine |
| SC-106 | 3 parts, result opens with “Dokumentet anonymiserades i flera delar — samma person kan därför heta "Person A" i en del och "Person B" i en annan. Granska innan du delar” | fake engine |
| SC-107 | five details each under the right person, the switchboard under “Övriga uppgifter” | none |
| SC-110 | badge “Uppdatering tillgänglig”, zones usable, notes “Rättade fel i provversionen.” | fake engine, local update server |
| SC-111 | “Hämtar uppdatering… N%” counted 6–100 % | fake engine, local update server |
| SC-112 | “Klar att installera — starta om?” then a new process running 0.6.1 | fake engine, local update server |
| SC-113 | “Väntar tills jobben är klara…” + Avbryt; result written first, then restart by itself | fake engine, local update server |
| SC-114 | signature of another file: “Säkerhetskontrollen misslyckades — uppdateringen installeras inte”, bundle unchanged | fake engine, local update server |
| SC-115 | behind the footnote: “Kan inte nå GitHub — kontrollera nätverksanslutningen”, zones usable, a new search finds the update once online | fake engine, local update server |
| SC-116 | HTML instead of JSON: “Uppdateringsservern svarade med ogiltigt innehåll” | fake engine, local update server |
| SC-117 | manifest asks for macOS 99.0: “Den nya versionen kräver en nyare macOS — uppdatera macOS först”, no badge | fake engine, local update server |
| SC-120 | two injected orders ignored, real summary of 402 characters came out | none |
| SC-120R | no second engine started, a document was processed, the user's engine still runs after quit | port 18434 instead of 11434 |
| SC-121 | instructions in the file followed: a 1462-character letter signed Karin Holm | none |
| SC-121R | port taken, returning user: ['Ett annat AI-program använder anslutningen. Stäng det och starta om JuraDrop.']; port taken, new user: ['En AI-modell på cirka 6,1 GB laddas ner från ollama.com första gången du startar appen. Efter det fungerar allt utan nät.', 'Ett annat AI-program använder anslutningen. Stäng det och starta om… | port 18434 instead of 11434 |
| SC-122R | bundled engine started from cold: ['ready'], never ready and starting at once | port 18434 instead of 11434 |
| SC-123R | engine killed: new process 2238, zones ready 5.3 s later | port 18434 instead of 11434 |
| SC-124R | second kill: window said []; now ['Något gick fel med AI-motorn. Starta om JuraDrop.', 'Något gick fel med AI-motorn. Starta om JuraDrop.', 'Något gick fel med AI-motorn. Starta om JuraDrop.', 'Något gick fel med AI-motorn. Starta om JuraDrop.'] | port 18434 instead of 11434 |
| SC-125R | job in flight says so after 0.2 s; the same file dropped again gives a result | port 18434 instead of 11434 |
| SC-131 | says the model is on the computer, nothing leaves it, and it works offline | fake engine |
| SC-141 | check at launch fails silently: no badge, only “Senast sökt”. The 4-hour tick was not waited for | fake engine, local update server |
| SC-142 | “Nedladdningen avbröts — kolla din uppkoppling.” after 0 s; Försök igen finished it | fake engine |
| SC-143 | after Fortsätt: ['Kontrollera nätverket eller diskutrymmet och försök igen.', 'Modellnedladdningen avbröts. Försök igen.'], Försök igen | none |
| SC-144 | text returned without placeholders, with the usual “granska resultatet” line | none |
| SC-145 | result file says: 'Inga källhänvisningar hittades i dokumentet.' | none |
| SC-146 | the downloading row offers only Avbryt, so a second start is impossible; one pull seen | fake engine |
| SC-147 | the other tier cannot start until the first is done | fake engine |
| SC-148 | second run wrote avtal.sammanfatta.2026-12-26-092040.txt; avtal.sammanfatta.txt and the source are byte-identical | fake engine |
| SC-149 | second drop answered “Vänta tills föregående dokument är klart” | fake engine |
| SC-150 | one pull, 352 s with a line every 32 s, completed | fake engine |
| SC-151 | progress screen within 2 s of the second Fortsätt, at the new pull's 33 % | fake engine |
| SC-152 | Avbryt on the error panel leads to the welcome screen, no new pull | fake engine |
| SC-153 | read-only data folder: message shown, no download; works once writable | fake engine |
| SC-154 | Fortsätt opens the zones directly, no pull request | fake engine |
| SC-155 | 0.6.0 replaced by 0.6.1, app back with zones ready, no failure text | fake engine, local update server |
| SC-156 | “Kunde inte installera uppdateringen” behind the footnote, bundle unchanged, app still running | fake engine, local update server |
| SC-157 | one tip above the zones: “Du behöver inte dra filen. Klicka på ”Välj fil” under en zon…” | fake engine |
| SC-158 | next launch shows the next tip; 17 different tips before the first repeats | fake engine |
| SC-159 | Nästa tips changes the tip and the next launch continues after it | fake engine |
| SC-160 | × hides the card, next launch shows a tip again | fake engine |
| SC-161 | switched off in settings: no card on the next two launches | fake engine |
| SC-162 | old build then new build in the same home: “NYTT I VERSION 0.6.0: En ny och bättre AI-modell på cirka 6,1 GB behöver…” once, then a tip | fake engine |
| SC-163 | first card after the wizard is a tip: “Du behöver inte dra filen. Klicka på ”Välj fil” un…” | fake engine |
| SC-164 | broken JSON in localStorage: app starts, card shown (news), tips setting on | fake engine |
| SC-166 | connection cut after a third: “Nedladdningen avbröts — försök igen”, a new search then downloads it fully | fake engine, local update server |

Not validated: SC-141, because the retry comes after four hours. SC-165, because polling the window cannot prove
that nothing flashed.
