# Decision log (ADR)

Záznam rozhodnutí a postupu při řešení interview úlohy Viagem a.s. – AI konzultant.
Pracuji s Claude Code (Opus 5.5) jako párovým nástrojem; u každého rozhodnutí je uvedeno,
kdo co navrhl a proč jsem zvolil danou variantu.

Formát: **Kontext → Zvažované možnosti → Rozhodnutí → Důsledky**.

## Časový log

| Datum | Od–do | Co | Poznámka |
|---|---|---|---|
| 2026-11-23 | 18:20–18:40 | Analýza zadání, rešerše zdrojů, plán | Claude Code v plan mode; plán viz níže ADR 001–007 |
| 2026-11-23 | 18:40–18:42 | Založení projektu, ADR 001–007 | uv balíček, git |
| 2026-11-23 | 18:42–18:52 | Fetchery (WFS, API KN, BPEJ, LPIS, AOPK, záplavy, ortofoto) | ověření endpointů → ADR 008, osobní údaje LPIS → ADR 009 |
| 2026-11-23 | 18:52–18:56 | LLM vrstva: schéma, pravidla, prompt v0, backend `claude -p` | |
| 2026-11-23 | 18:56–19:48 | Hledání kandidátů a výběr 15 test cases, zamrazení, eval harness | při zamrazení nalezeny 3 chyby deterministické vrstvy (ITERACE v0.1) |
| 2026-11-23 | 19:48–19:54 | Streamlit UI, README | |
| 2026-11-23 | 19:52–20:05 | Eval v0 → prompt v1 → eval v1 | 41/45 → 45/45 |
| 2026-11-23 | 20:05–20:15 | Hold-out sada (6 náhodných parcel), ruční kontrola → v2 | 30/30 + 18/18 |
| 2026-11-23 | 20:15–20:30 | Reflexe, README, balení | API KN klíč zatím chybí → PK/EN a plomba neotestované |

---

## ADR 001 – Komu nástroj slouží: investor do zemědělské a lesní půdy

**Kontext.** Zadání nechává otevřené, „co Viagem od nástroje potřebuje“. Rešerše (výroční zpráva
2023 ve Sbírce listin, IČ 04817320) ukázala, že hlavní činností skupiny je obchod se
**zemědělskými a lesními pozemky** (dcery Českomoravské zemědělství s.r.o., Slovenské
poľnohospodárstvo s.r.o.).

**Možnosti.** (a) Obecné hodnocení nemovitosti, (b) developerská optika, (c) optika investora do půdy.

**Rozhodnutí.** (c). Hodnotím bonitu a třídu ochrany ZPF, obhospodařovatelnost (tvar, přístup,
výměra), právní čistotu (spoluvlastnictví, břemena, zástavy, plomby), omezení (Natura, ZCHÚ,
záplavy) a teprve jako bonus developerský upside.

**Důsledky.** Taxonomie a rubrika skóre jsou šité na půdu; zastavěná parcela ve městě je pro
Viagem typicky „mimo profil“, ne „špatná“ – to musí výstup umět říct.

## ADR 002 – „Prompt“ jako malá součást systému, ne hlavní řemeslo

**Kontext.** Zadání chce prompt a hodnotí jeho kvalitu. Můj názor: u současných modelů
(Claude 5) je přínos ladění formulací malý; spolehlivost dělá to, **co model dostane** (fakta
s provenance), **co smí vrátit** (JSON schema), **co rozhodne kód** (tvrdá pravidla) a
**jak se to měří** (evaly s opakovanými běhy).

**Možnosti.** (a) Úplně bez promptu a obhajoba v reflexi, (b) krátký explicitní prompt + teze,
(c) agent s nástroji, který si data dohledává sám.

**Rozhodnutí.** (b). Prompt existuje jako samostatný soubor `prompts/system_prompt.md`
(deliverable), je krátký a jeho iterace jsou v `docs/ITERACE.md`. Agentní varianta (c)
zamítnuta: horší konzistence a reprodukovatelnost, víc míst, kde se to rozbije.

**Důsledky.** Iterace se týkají i schématu, pravidel a dat, nejen textu promptu – což je
přesně teze, kterou chci ukázat.

## ADR 003 – Plná automatizace sběru dat

**Kontext.** Zadání připouští ruční vložení dat; integrace na ČÚZK „není součást úlohy“.
Na pohovoru ale budou nástroj zkoušet na čerstvých parcelách.

**Možnosti.** (a) Jen ruční JSON, (b) hybrid, (c) plná automatizace (vstup = KÚ + číslo parcely).

**Rozhodnutí.** (c) – moje volba proti doporučení Claude (navrhoval hybrid kvůli času).
Důvod: živé zkoušení na pohovoru je nejsilnější demo a ruční dohledávání je přesně ta
nekonzistence, kterou má nástroj odstranit.

**Důsledky.** Vysoké časové riziko (pravděpodobně přes 8 h) – vědomě, popíšu v reflexi.
Každý zdroj musí selhat „slušně“ (`status: error`), aby výpadek jedné služby nezabil celé
vyhodnocení. Zamrazené fact sheety v evalech zajistí reprodukovatelnost.

## ADR 004 – GIS dělá kód, LLM syntetizuje

**Rozhodnutí.** Průniky parcely s vrstvami (Natura, záplavy, LPIS, BPEJ…), výměry, tvar a
přístup počítá deterministický kód. LLM dostává hotová fakta s ID a provenance
(`source`, `fetched_at`, `status: ok|missing|error`) a musí na ně v odůvodnění odkazovat.
Tvrdá pravidla (např. parcela neexistuje, aktivní zóna záplav) vyhodnocuje kód a model je
nesmí přebít.

**Důvod.** LLM v prostorových výpočtech halucinuje a není deterministický; tím, že mu je
nedám, odstraním celou třídu chyb a zlepším konzistenci.

## ADR 005 – Python CLI + Streamlit

**Rozhodnutí.** Balíček `viagem` (uv, Python 3.12) s CLI `fetch / assess / eval` pro dávkové
testy a Streamlit UI pro živé demo (zadám parcelu → vidím mapu, fakta a vyhodnocení).

## ADR 006 – LLM přes předplatné Claude, vyměnitelný backend

**Kontext.** Nechci platit API; mám předplatné Claude.

**Ověřeno (dokumentace Claude Code).** `claude -p` se autentizuje předplatným, pokud není
nastaven `ANTHROPIC_API_KEY`. Podporuje `--json-schema` (výsledek v `structured_output`),
`--safe-mode` (bez CLAUDE.md, skillů, MCP – reprodukovatelnost), volbu modelu.
Teplota/seed nejsou dostupné → konzistenci měřím opakovanými běhy.
Omezení: přihlášení předplatným nelze použít v produktu nabízeném třetím stranám;
pro osobní nástroj na vlastním stroji OK.

**Rozhodnutí.** `ClaudeCodeBackend` (subprocess `claude -p`) jako výchozí,
`AnthropicBackend` (API klíč) jako alternativa za stejným rozhraním.

**Důsledky.** V produkčním nasazení pro Viagem by se použilo API (a umožnilo by i nastavit
parametry vzorkování) – zmíním v reflexi.

## ADR 007 – Testovací parcely: skutečné, vybrané podle typů selhání

**Rozhodnutí.** Nejdřív definuji typy případů, „kde to praskne“ (Natura, aktivní zóna, parcela
bez přístupu, úzký pruh, spoluvlastnictví, plomba, intravilán, neexistující číslo, výpadek
zdroje, rozpor KN vs LPIS…), pak k nim dohledám skutečné parcely. Očekávané výstupy jsou
**aserce** (verdikt v množině, povinné flagy, povinné `data_gaps`), ne přesná textová shoda.

## ADR 008 – Výběr zdrojů po ověření endpointů

**Kontext.** Plán počítal s 8 zdroji. Než jsem začal psát kód, ověřil jsem každý endpoint
(curl, GetCapabilities, OpenAPI spec). Přehled je v `docs/ZDROJE.md`.

**Zjištění, která změnila plán.**
- Free **REST API KN** vrací i **BPEJ s výměrami, způsoby ochrany a plomby**. BPEJ tedy nemusím
  počítat prostorovým průnikem. Nevrací ale vlastníky, břemena ani zástavy, takže právní
  čistota bude vždy jen částečná a výstup to musí přiznat (`data_gaps`).
- **INSPIRE CPX WFS** (bez klíče) obsahuje druh pozemku a způsob využití a umí vrátit sousední
  parcely. Přístup k cestě proto zjistím z katastru (soused = silnice / ostatní komunikace),
  bez OSM.
- Parcely **zjednodušené evidence (PK/EN)** ve WFS nejsou, protože nemají geometrii. Pro
  zemědělskou půdu po restitucích je to častý a důležitý hraniční případ.
- **ÚHÚL:** veřejné REST/WFS jsem nenašel, takže ho vypouštím. Lesní pozemek poznáme z KN.
- **LPIS** běží na `mze.gov.cz` (eagri.cz přesměrovává).

**Rozhodnutí.** Jádro tvoří WFS (geometrie a sousedé), API KN, eKatalog BPEJ, LPIS, AOPK,
záplavy a ortofoto. Když chybí API klíč, BPEJ se dopočítá průnikem s `BPEJ_WFS`.

## ADR 009 – Osobní údaje z LPIS

**Kontext.** LPIS veřejně uvádí jméno a adresu uživatele dílu, často fyzické osoby. Pro
výkup je důležité, **že** pozemek někdo obhospodařuje (pravděpodobný pacht) a **jaký typ
subjektu** to je. Jméno fyzické osoby k tomu potřeba není.

**Rozhodnutí.** U fyzických osob ukládám jen „fyzická osoba“, u právnických osob název
(veřejný rejstřík). Adresy neukládám vůbec. Do LLM ani do testovacích fixtur se tak jména
fyzických osob nedostanou (minimalizace dat, GDPR).
