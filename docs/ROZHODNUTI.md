# Rozhodnutí (ADR)

Proč je nástroj postavený tak, jak je. Pracuji s Claude Code jako párovým nástrojem;
kde jsem šel proti jeho návrhu, je to u rozhodnutí uvedené.

Formát: **Kontext → Zvažované možnosti → Rozhodnutí → Důsledky**.

ADR 001–009 jsou z interview úlohy (23. 11.), ADR 010–016 z rozšíření na pracovní nástroj (24.–30. 11.). Chronologie je v [POSTUP.md](POSTUP.md).

## ADR 001 – Komu nástroj slouží: investor do zemědělské a lesní půdy

> **Nahrazeno ADR 013** (25. 11.): Viagem pozemky vykupuje a přeprodává, dlouhodobě je nedrží.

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

---

## ADR 010 – Hromadné posouzení celého katastrálního území

**Kontext.** Posouzení jedné parcely předpokládá, že výkupčí ví, kterou parcelu zadat. V praxi
hledá, co v daném území stojí za oslovení vlastníka.

**Rozhodnutí.** Režim „Hromadně“: seznam všech parcel KÚ z ČÚZK (WFS `GetSpatialDataSet`,
bez klíče), filtr na straně appky (druh pozemku, bez stavby, výměra), pak stejná pipeline jako
u jedné parcely. Logika v `bulk.py`, UI jen volá.

**Důsledky.** Cena roste s počtem parcel, proto odhad ceny a času před spuštěním a limit počtu
parcel. Chyba jedné parcely se zapíše do řádku a dávku nezastaví. Paralelně běží 3 parcely,
aby se nepřetěžovaly veřejné registry.

## ADR 011 – Backend OpenRouter vedle předplatného Claude

**Kontext.** U dávek je cena LLM hlavní náklad a `claude -p` přes předplatné nejde použít
mimo můj počítač (ADR 006).

**Rozhodnutí.** Třetí backend `OpenRouterBackend` za stejným rozhraním: libovolný model
přes OpenRouter, ve Streamlitu výběr předvoleb (Claude přes předplatné, Claude přes
OpenRouter, levný Qwen, vlastní ID modelu). Backend říká, jestli umí obrázky
(`supports_image`). Modely `qwen/*` ortofoto nedostanou.

**Důsledky.** Levné modely nemají ortofoto, takže nepoznají rozpor mezi registry a realitou
(ITERACE v0, case 10). Evaly zatím běžely jen s Claude.

## ADR 012 – Historie posouzení v SQLite

**Kontext.** Při opakovaných dávkách nad stejným KÚ se platilo znovu za už posouzené parcely.
První verze si je pamatovala v JSON souboru.

**Rozhodnutí.** SQLite (`out/viagem.sqlite`, `store.py`): jedno posouzení = jeden řádek.
Dávka posouzené parcely přeskočí (lze vypnout). Ve Streamlitu režim Historie s hledáním a
filtry, klik na řádek otevře úplný detail z uloženého `assessment.json`. Starý JSON se
jednorázově naimportuje.

**Důsledky.** Lokální soubor, ne sdílená databáze; pro tým by to chtělo server. V demu na
cloudu je historie vypnutá (souborový systém se tam maže restartem).

## ADR 013 – Výkup a přeprodej místo investora do půdy (nahrazuje ADR 001)

**Kontext.** ADR 001 předpokládal, že Viagem půdu kupuje a drží. Ve skutečnosti pozemky
vykupuje levně a ve velkém, i malé a „neprodejné“, a prodává je dál. Prompt proto odmítal
přesně ty parcely, o které Viagem stojí (úzký pruh v bloku, který někdo obhospodařuje,
zahrada mezi zahradami).

**Rozhodnutí.** Hodnota parcely = kdo ji koupí: uživatel v LPIS, sousedé, developer nebo obec.
Zahrady a pozemky u zástavby jsou v profilu. Malá výměra, úzký pruh a chybějící přístup samy
nevedou na `NEZAJEM`. Summary musí jmenovat pravděpodobného kupce. Změna se týká promptu i
popisů ve schématu.

**Důsledky.** Upravený eval case 09 (úzký pruh v LPIS je teď `ZAJEM`/`PROVERIT`) a nový case 16.
Celá sada ani hold-out s novým promptem zatím neběžely, jen 7 dotčených cases po 1 běhu
(ITERACE v3).

## ADR 014 – Seznam parcel z CSV

**Kontext.** Výkupčí často nemá celé KÚ, ale konkrétní seznam parcel, často z více KÚ.

**Rozhodnutí.** V režimu Hromadně jde místo KÚ nahrát CSV `ku;parcela`. Parser
(`parcel_csv.py`) je tolerantní: hlavička volitelná, oddělovač `;` `,` nebo tabulátor,
UTF-8 i Windows-1250 (export z Excelu), KÚ jako název nebo kód. Každý řádek se dohledá v
katastrální mapě. Dávka proto pracuje s dvojicemi (kód KÚ, parcela).

**Důsledky.** Řádky, které nejde posoudit, appka vypíše s důvodem a nespadne. Limit 500 řádků.
U CSV se parcely zaškrtávají ručně místo číselného limitu.

## ADR 015 – Veřejné demo na Streamlit Cloudu

**Kontext.** Chci nástroj ukázat bez instalace, ale veřejný odkaz na placené LLM je riziko.

**Rozhodnutí.** Demo režim zapíná přítomnost `DEMO_PASSWORD` v secrets: heslo, jen OpenRouter
předvolby, bez historie, limit běhů LLM na relaci (`DEMO_MAX_RUNS_PER_SESSION`) i celkem
(`DEMO_MAX_RUNS`). Hromadné posouzení je v demu dostupné, každá parcela = 1 běh LLM.

**Důsledky.** Celkové počítadlo je v paměti procesu a nuluje se restartem appky. Na demo to
stačí, na veřejný provoz ne.

## ADR 016 – Hromadné posouzení ve dvou ručních krocích

**Kontext.** Dávka pouštěla stahování faktů i LLM najednou. O části parcel přitom rozhodnou
už fakta a pravidla (plomba, parcela neexistuje, katastr nedostupný) a cenu jsem znal jen
odhadem z počtu parcel před tímto vyřazením.

**Rozhodnutí.** Dva kroky, každý se spouští ručně:
1. `bulk.fetch_many`: fakta z registrů a tvrdá pravidla, bez LLM. Vyřazené parcely jsou hned
   ve výsledcích s důvodem.
2. `bulk.assess_many`: LLM jen pro parcely, které krokem 1 prošly a zůstaly zaškrtnuté.
   Před spuštěním odhad ceny a času.

**Důsledky.** LLM se platí jen tam, kde má co rozhodnout, a výkupčí před placeným krokem vidí,
co posílá. Do historie i do limitu dema se počítá až krok 2.
