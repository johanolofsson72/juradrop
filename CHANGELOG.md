# Changelog

Alla noterbara ändringar i JuraDrop dokumenteras här.

Formatet följer [Keep a Changelog](https://keepachangelog.com/sv/1.1.0/), och projektet använder [Semantic Versioning](https://semver.org/lang/sv/).

## [Unreleased]

## [0.6.2] - 2026-12-26

### Fixed
- **Långa dokument översätts nu i sin helhet.** Till engelska, Till svenska, Förenkla och Anonymisera kunde tappa en stor del av texten i dokument längre än några sidor, och zonen visade ändå att allt var klart. Har du kört ett längre dokument i en tidigare version bör du köra det igen.
- Appen upptäcker nu när AI-motorn inte hinner skriva klart. Då delas texten upp och körs igen. Går det ändå inte får du ett felmeddelande i stället för en ofullständig fil.

### Security
- **Dokument kan inte längre skickas via en webbproxy.** Hade datorn en proxy inställd gick trafiken till den lokala AI-motorn genom den, med dokumentets text. Nu går den alltid direkt till motorn på din egen dator.

## [0.6.1] - 2026-12-26

### Fixed
- **JuraDrop fungerar nu på datorer där Ollama inte redan är installerat.** Den inbyggda AI-motorn kraschade vid start på grund av en felaktig inställning.
- Förloppet för modellhämtningen gäller nu hela modellen. Tidigare gick mätaren till 100 % efter den första filen och började sedan om från noll.
- "Väntar på nätverk…" visas nu när nätet försvinner under hämtningen.
- Är disken full säger appen det, både före och under hämtningen.
- Den gamla dialogrutan som låg ovanpå välkomstskärmen är borta. Välkomstskärmen berättar i stället att modellen hämtas från ollama.com.
- Den som redan har kommit igång ser inte längre välkomstskärmen en kort stund vid start.
- Släpper du ett dokument på en zon som arbetar får du veta att du behöver vänta, och Avbryt finns kvar.
- Zonerna tar inte emot dokument förrän AI-motorn är redo.
- Kraschar AI-motorn mitt i ett dokument visas ett fel i zonen. Kraschar den igen säger appen att du behöver starta om.
- Utan nät säger uppdateringen att den inte når GitHub, inte att servern svarade fel. Bryts hämtningen av en uppdatering får du veta det.
- Appen erbjuder inte längre uppdateringar som kräver en nyare version av macOS än den du har.

### Security
- Ollamas molnmodeller är avstängda i den inbyggda AI-motorn.

## [0.6.0] - 2026-12-25

### Viktigt före uppdateringen
- **Appen kräver nu macOS 14 (Sonoma) eller senare.** AI-motorn är byggd för macOS 14. Har du en äldre version av macOS ska du stanna på 0.5.0.
- **En ny AI-modell på cirka 6,1 GB laddas ner första gången du startar 0.6.0.** Zonerna går inte att använda förrän den är klar, så uppdatera när du har ett bra nät och minst 8 GB ledigt på disken.

### Changed
- **Nya AI-modeller** (spec 053). Alla tre valen är nu Gemma 4. Vi jämförde åtta modeller på appens egna uppgifter, och de nya lämnade kvar klart färre namn när de anonymiserade. Ingen modell hittar alla namn varje gång, så läs igenom resultatet innan du delar det.
- Snabb är nu 4,3 GB, Smart 6,1 GB och Stor 7,2 GB. Den gamla Snabb kunde fastna och skriva i all oändlighet.
- Körde du Snabb eller Stor går appen tillbaka till Smart efter uppdateringen. Ladda ner den modell du vill ha under Inställningar.
- De gamla modellerna ligger kvar på disken. Appen raderar dem inte.
- AI-motorn Ollama är uppdaterad från 0.24 till 0.40.26, och nästan alla andra beroenden till senaste version.

### Fixed
- PDF:er som går att öppna utan lösenord men är skyddade mot redigering kan nu läsas.

### Security
- De flesta kända sårbarheterna i beroendena är borta. De som är kvar har ingen rättad version ännu och ligger i testverktyg eller i kod som appen inte använder.

## [0.5.0] - 2026-09-25

### Added
- **Ett tips varje gång du startar appen** (spec 051). Ett kort tips ovanför zonerna visar något du kanske inte visste att appen kan, till exempel egna instruktioner, ”Välj fil” eller IRAC-zonen. Det är ett nytt tips varje gång. Du kan klicka fram nästa, stänga det, eller stänga av tipsen helt under Inställningar → Start.
- **”Nytt i versionen”** Första gången du startar en ny version får du se vad som ändrats. Det visas en gång och sedan kommer tipsen tillbaka. Allt finns i appen, så inget hämtas från nätet.

### Fixed
- **Uppdateringar startar om appen som de ska** (spec 050). På Mac installerades uppdateringen, men appen visade ändå "misslyckades" och fortsatte köra den gamla versionen tills du stängde den själv. Nu startar den om direkt på den nya versionen. Men själva uppdateringen till 0.5.0 sköts fortfarande av 0.4.1, som har felet kvar. Kommer du från 0.4.1 får du alltså stänga appen med Cmd+Q och öppna den igen en sista gång.
- **Nedladdningen av AI-modellen ger inte upp på långsamma nät.** Förut avbröts den efter fem minuter oavsett hur det gick, och på en vanlig hemmauppkoppling räckte det sällan för 3,3 GB. Nu får den ta den tid den behöver. Den avbryts bara om inget alls kommer in på 90 sekunder.
- **"Avbryt" och "Försök igen" i välkomstguiden fungerar igen.** Efter en avbruten nedladdning eller för lite diskutrymme kunde guiden fastna, och Avbryt-knappen på felsidan gjorde ingenting.
- **Rätt modellnamn i resultatfilen.** Word-filen skrev alltid "gemma3:4b", även när du körde Snabb eller Stor.
- **Rätt storlek på nedladdningen.** Guiden sa "cirka 2 GB", men modellen är 3,3 GB. Förloppet och tidsuppskattningen stämmer nu.
- **Cmd+Q stänger av AI-motorn.** Förut fortsatte den att ligga kvar i minnet tills nästa start.
- Om ditt val inte kunde sparas, eller om en fil inte gick att skicka till en zon, får du nu ett tydligt felmeddelande i stället för att ingenting händer.

### Changed
- **En användarguide på svenska** (spec 052) i `docs/anvandarguide.md`. Den går igenom installation, alla tolv zoner, inställningar, uppdateringar och vad felmeddelandena betyder. README:n är uppdaterad med rätt storlek på modellen och rätt adress för uppdateringskollen.
- Uppdaterade beroenden under huven: Tauri 2.11.6, uppdateringsmodulen 2.12, React-typer som matchar React 18 och Node 22 i byggkedjan. Inga funktioner ändras av det.

### Security
- Appens gränssnitt kan inte längre starta eller stoppa program. Det sköts helt av appens kärna.
- En uppdatering installeras bara om det är exakt den version som laddades ner och kontrollerades.

## [0.4.1] - 2026-06-20

En liten men viktig integritetsfix i anonymiseringen, plus en omgång härdning under huven.

### Fixed
- **Anonymiseringen täpper till ett kantfall** (spec 048): om ett telefonnummer stod ihopklistrat med ett postnummer utan något ord emellan (t.ex. "100 00 01-000 00 00") maskades förut bara postnumret innan texten gick till AI-modellen — telefonnumret följde med ända fram till modellen. Efterkontrollen fångade det ändå, så inget lämnade datorn, men nu maskas båda redan innan modellen ser något.

### Changed
- Integritetskärnan har gåtts igenom ordentligt: fler tester, mutationstestning och en säkerhetsgranskning av koden som maskar personuppgifter. Inget syns utåt, men skyddet står på stadigare grund.

## [0.4.0] - 2026-06-08

Anonymiseringen blev mycket vassare den här rundan — driven av testaren Mejas
fråga ("borde inte adresser och postnummer också anonymiseras?") och två skarpa
testkörningar.

### Added
- **Postnummer anonymiseras** (spec 045): ett postnummer som "114 35" byts mot [Postnr 1] redan innan AI-modellen ser texten — även den variant Word sparar med hårt mellanslag. Står ett postnummer kvar i resultatet får du en varning om att hela adressraden bör granskas.
- **Gatuadresser anonymiseras** (spec 046): "Storgatan 5" och "Lillgatan 12B" byts mot [Adress 1] i appen i stället för att lita på att AI-modellen kommer ihåg att göra det — det gjorde den inte.
- **Hela adressrader blir en platshållare** (spec 047): "Lökgatan 1, 32456 Stockholm" blir [Adress 1] — gata, postnummer och ort i ett svep, även postnummer skrivet utan mellanslag.

### Fixed
- Telefonnummer kapades ibland på mitten ("070-123 45 67" blev "[Telefon 1] 67"). Nu fångas hela numret.
- Adressplatshållaren behåller sina hakparenteser i resultatet, precis som de andra platshållarna.

### Privacy
- Postnummer, gatuadresser och hela adressrader byts ut på din dator innan något skickas till den lokala AI-modellen. Ingen ny nätverkstrafik.

## [0.3.0] - 2026-06-05

Hela versionen är driven av den första externa betatestrundan — varje punkt
nedan spårar tillbaka till en testares konkreta observation.

### Added
- **Egna instruktioner** (spec 041): ett fält ovanför zonerna där du kan styra nästa körning ("fokusera på skadeståndsfrågan"). Instruktionen gäller vilken zon som helst, skickas bara till AI-modellen på din dator och sparas aldrig — fältet är tomt vid varje appstart.
- **Citatgaranti** (spec 044): skriv "behåll citaten" i instruktionsfältet och släpp på en översättningszon, så bevaras citattecken-markerad text ordagrant. Appen maskar citaten innan AI-modellen ser texten och återställer dem efteråt — en garanti, inte en förhoppning.
- **Synlig integritet** (spec 042): raden "Dina dokument bearbetas av lokala AI-modeller på din dator och lämnar den aldrig." står alltid under zonerna, och hjälppanelen listar ärligt appens enda två nätanvändningar (modellnedladdningen och uppdateringskollen).
- **Långa dokument bearbetas i delar** (spec 038): en 100-sidig dom sammanfattas i sin helhet — zonen visar "Bearbetar del i av n…" och väver sedan ihop delarna. Den gamla trunkeringen vid ~20 sidor är borta.
- Nativ XCUITest-svit (spec 037) som kör den riktiga appen — fönster, IPC och filväljare på riktigt (utvecklarverktyg, körs lokalt).

### Changed
- **Anonymisera ersätter personnummer, telefonnummer och e-post deterministiskt** (spec 039): strukturerade personuppgifter byts ut med regler innan AI-modellen ser texten — de kan inte längre läcka igenom, oavsett modell.
- **Plocka ut kontaktuppgifter grupperar per person** (spec 040): "## David Dahl" med hans adress, telefon och e-post under sig, i stället för kategorilistor. Uppgifter utan säker ägare hamnar under "Övriga uppgifter".
- Resultatfilen öppnas nu med fönsterfokus (öppningen kunde tidigare landa bakom appfönstret).
- Samtyckesrutan och välkomstguiden säger "din dator" konsekvent och lovar inte mer än vad som är sant.

### Fixed
- Hjälppanelen visade fortfarande ett PAGES-märke trots att `.pages`-stödet togs bort i 0.2.0 (spec 043).
- README beskrev nio zoner i ett 3×3-rutnät — uppdaterad till verklighetens tolv i 3×4.

## [0.2.0] - 2026-06-03

### Added
- **Tolv dropzoner** — rutnätet är nu 3×4. Tre nya studiemetod-zoner (spec 036) som bara bearbetar det du släpper, utan att hitta på lagrum eller rättsfall:
  - **Identifiera rättsfrågorna** — listar de rättsfrågor ett rättsfall, PM eller tentafråga väcker (utan att besvara dem).
  - **Strukturera (IRAC)** — formar om ett svar under rubrikerna Rättsfråga → Gällande rätt → Subsumtion → Slutsats.
  - **Förklara begreppen** — plockar ut juridiska facktermer och förklarar var och en på vanlig svenska.
- Tre dropzoner sedan tidigare i samma serie: **Plocka ut kontaktuppgifter**, **Generera juridisk text** och **Källförteckning**.
- Hjälpsystem: en `(?)`-ikon på varje zonkort med en kort förklaring, plus en hjälp-ikon i fönsterlisten som öppnar en panel med längre förklaringar för alla zoner.
- On-demand modellnedladdning i inställningarna (spec 027): ladda ner **Snabb** eller **Stor** direkt från panelen med progress, avbryt och felhantering.
- Klicka **Välj fil** per zon (spec 016) som tangentbords- och tillgänglighets­alternativ till drag-och-släpp.
- Lokal, frivillig felsökningslogg (spec 025) — av som standard, innehållsfri (kan aldrig logga dokumenttext), aldrig utgående.
- Automatisk PII-koll på **Anonymisera**-resultatet (spec 014): flaggar kvarvarande personnummer/e-post/telefon i sidofilen.

### Changed
- **Tryckfärdig dokumentformatering** (spec 036): Times New Roman, luft mellan stycken, feta rubriker och riktiga indragna Word-punktlistor — resultatet går att använda utan redigering.
- Robustare samexistens med en egen Ollama (spec 026): appen återanvänder en Ollama som redan kör på `127.0.0.1:11434` istället för att tysta alla zoner bakom en "redo"-rubrik. Drag-över-markering + rätt släpp-pekare.
- Fönstret startar 1160×1000 så alla tolv zoner syns utan att scrolla.
- Konstitutionen bumpad 1.1.0 → 1.2.0 (spec 036, MINOR — sex → tolv zoner). Ingen princip försvagad.

### Security
- **Strikt Content-Security-Policy** (spec 030): WKWebView får bara nå localhost-Ollama + ipc — `csp: null` är ersatt med en låst policy som gör integritetslöftet till en strukturell vägg.
- **Prompt-injection-ramning** (spec 022): det släppta dokumentet behandlas som data, inte instruktioner, så text inuti dokumentet inte kan kapa systemprompten.
- **Läs-/idle-timeout på modellnedladdning** (spec 034): en tyst stallad nedladdning hänger inte längre kvar i "laddar ned" för evigt — den faller tillbaka till nätverksfelet med **Försök igen**.
- **Panic-spärr** (spec 035): en clippy-ratchet hindrar nya `unwrap()`/`expect()` i dokument- och kommando-modulerna från att slinka in.
- CI kör alla kvalitetsgrindar på varje push (spec 031), plus `cargo audit` + `npm audit` och Dependabot (spec 032).
- Robusthetsbatteri mot trasig/illvillig indata till parsrarna (spec 015): ingen panik, ingen hängning, ingen läckt stack-trace.

### Fixed
- En render-krasch i gränssnittet visar nu ett lugnt svenskt fel med omstartsknapp i stället för vit skärm (spec 023).
- Filer större än 50 MB ger ett vänligt svenskt "filen är för stor"-fel i stället för att läsas in i minnet och riskera krasch (spec 024).
- `.pages` stöds inte längre på ett missvisande sätt — en släppt `.pages` ger en ärlig uppmaning att först exportera till Word eller PDF (spec 028).

## [0.1.0] - 2026-05-29

Första publika beta-utgåva.

### Added
- Sex svenska dropzoner: **Sammanfatta**, **Till engelska**, **Till svenska**, **Punktlista**, **Anonymisera** och **Förenkla**.
- Sju indataformat: `.docx`, `.pdf`, `.txt`, `.md`, `.rtf`, `.pages` och `.odt`. Resultatfilen följer indataformatet där en ren Rust-skrivare finns; långsvansformaten (`.rtf`, `.pages`, `.odt`) sparas alltid som `.docx`-sidofil.
- Inbäddad lokal Ollama-sidecar med modellen `gemma3:4b` (Smart-nivån). Allt körs på `127.0.0.1:11434`; inget dokumentinnehåll lämnar din Mac.
- Välkomstguide vid första start: laddar ner AI-modellen (~3 GB) med svensk progressindikator, ETA, avbryt-knapp och nätverkspaus.
- Inställningspanel (kugghjul uppe till höger) med tre modell-nivåer:
  - **Snabb** (`llama3.2:1b`, ~1.3 GB) — snabbast och minst.
  - **Smart** (`gemma3:4b`, ~3.3 GB) — standardvalet, bra balans.
  - **Stor** (`gemma3:12b`, ~8.1 GB) — bästa kvaliteten.
- Auto-uppdaterare: hämtar signerade uppdateringar från GitHub Releases var fjärde timme; väntar med omstart tills aktiva jobb är klara.
- Cmd+, öppnar inställningspanelen (macOS-konvention).
- Auto-följer systemets ljus/mörkt-läge via SF Pro-typografi.
- Felåterhämtning: sidecar-krasch detekteras + en (1) automatisk omstart per appsession. Vid andra krasch visas svenska felet **AI-motorn svarar inte. Starta om JuraDrop.** tills användaren startar om appen själv.
- Signerad + notariserad DMG via GitHub Actions; signaturverifiering på alla uppdateringar.
- Engelsk-läckage-spärr i CI: 14 förbjudna substrängar (panicked at, RUST_BACKTRACE, Box<dyn med flera) får inte förekomma i något användarsynligt strängfält.
- Telemetri-spärr i CI: 18 förbjudna biblioteksnamn (sentry, plausible, posthog med flera) får inte förekomma i någon dependency-manifest. JuraDrop samlar in noll data.

### Security
- Privacy-by-architecture: inga molntjänster för AI-inferens, ingen telemetri, ingen analys av dokumentinnehåll. Den enda utgående trafiken är (1) Tauri-uppdaterarens manifest-koll mot GitHub Releases och (2) första nedladdningen av Ollama-modellen från `ollama.com`. Båda innehåller noll användarinnehåll.

[Unreleased]: https://github.com/johanolofsson72/juradrop/compare/v0.4.0...HEAD
[0.4.0]: https://github.com/johanolofsson72/juradrop/compare/v0.3.0...v0.4.0
[0.3.0]: https://github.com/johanolofsson72/juradrop/compare/v0.2.0...v0.3.0
[0.2.0]: https://github.com/johanolofsson72/juradrop/compare/v0.1.0...v0.2.0
[0.1.0]: https://github.com/johanolofsson72/juradrop/releases/tag/v0.1.0
