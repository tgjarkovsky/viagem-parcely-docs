# Postup

Jak projekt vznikal, v pořadí, jak šla práce. U každého kroku: co jsem udělal a proč.
Detail rozhodnutí je v [ROZHODNUTI.md](ROZHODNUTI.md), iterace promptu a evaly v [ITERACE.md](ITERACE.md).

Kód psal Claude Code (Opus a Sonnet). Moje práce byla rozhodovat, co se staví, ověřovat zdroje a výstupy a říkat, co je chyba promptu, dat nebo kódu.

Projekt má dvě fáze:
1. **Interview úloha (23. 11.)**: posouzení jedné parcely, prompt, evaly, reflexe. Za zhruba 2 hodiny.
2. **Rozšíření na pracovní nástroj (23.–30. 11.)**: hromadné posouzení celého KÚ nebo seznamu parcel, levnější modely, historie, demo na webu.

Časy u fáze 1 jsou pracovní úseky. U fáze 2 jsou to časy commitů, takže ukazují pořadí, ne délku práce.

---

## Fáze 1: interview úloha (23. 11.)

| Čas | Co | Výsledek |
|---|---|---|
| 18:20–18:40 | Analýza zadání, rešerše Viagem a zdrojů, plán v plan mode | ADR 001–007 |
| 18:40–18:42 | Založení projektu (uv balíček, git) | |
| 18:42–18:52 | Fetchery: ČÚZK WFS, API KN, BPEJ, LPIS, AOPK, záplavy, ortofoto; fact sheet | ověření endpointů → ADR 008, osobní údaje z LPIS → ADR 009 |
| 18:52–18:56 | LLM vrstva: schéma výstupu, tvrdá pravidla, prompt v0, backend `claude -p` | |
| 18:56–19:48 | Výběr 15 skutečných parcel podle typů selhání, zamrazení fact sheetů, eval harness | při zamrazení nalezeny 3 chyby v mém kódu (ITERACE v0.1) |
| 19:48–19:54 | Streamlit UI, README | |
| 19:52–20:05 | Eval v0 → prompt v1 → eval v1 | aserce 41/45 → 45/45 |
| 20:05–20:15 | Hold-out sada (6 náhodných parcel), ruční kontrola → v2 | 30/30 a 18/18 |
| 20:15–20:30 | Reflexe, README, odevzdání | |

**Opravy po odevzdání (večer 23. 11.)**, nalezené při zkoušení na Windows a s klíčem k API KN:
- CLI i volání `claude -p` přepnuté na UTF-8. Na Windows padaly kvůli češtině (cp1250/cp1252).
- Odpověď API KN „nevyhovují žádná data“ se brala jako výpadek zdroje. Teď znamená „parcela neexistuje“, takže pravidla správně vrátí `PARCELA_NEEXISTUJE`.
- Sekce Zdroje v UI: místo osmi řádků s ikonami jedna řádka se souhrnem. Ikona ✅ znamenala jen „dotaz proběhl“, ne „parcela nalezena“, a to mátlo.

---

## Fáze 2: rozšíření na pracovní nástroj (24.–30. 11.)

Posouzení jedné parcely odpovídá na zadání, ale výkupčí neví předem, kterou parcelu zadat. Potřebuje projít celé katastrální území nebo seznam parcel a dostat krátký seznam, které stojí za oslovení. Odtud hromadné posouzení a všechno, co z něj vyplynulo: cena za LLM, paměť už posouzených parcel a demo pro lidi bez `claude` na počítači.

### 24. 11. Hromadné prohledávání KÚ (ADR 010)
- Zadám KÚ a appka stáhne všechny jeho parcely z ČÚZK (WFS `GetSpatialDataSet`).
- Filtr checkboxy: druh pozemku, jen bez stavby, výměra od–do.
- Před spuštěním odhad ceny a času (0,07 $ a 33 s na parcelu, průměr z evalů) a limit počtu parcel. Celé KÚ má stovky až tisíce parcel, bez limitu by jedno kliknutí stálo desítky dolarů.
- Chyba jedné parcely dávku nezastaví. Výsledky jdou stáhnout jako CSV.
- Kód: `src/viagem/bulk.py`, režim „Hromadně“ ve Streamlitu, testy `tests/test_bulk.py` (bez sítě a bez LLM).

### 25. 11. Levnější a rychlejší dávka
- **Plomby se vyřadí před LLM** (verdikt `VYŘAZENO`). Parcela v probíhajícím řízení se stejně nevykoupí, takže na ni nemá smysl platit LLM (`rules.bulk_exclusion`).
- **Paměť posouzených parcel.** Napřed JSON soubor, ještě týž den nahrazený SQLite (`out/viagem.sqlite`, `store.py`): každé posouzení je řádek, při dalším běhu se posouzené parcely přeskočí (přepínač „Posoudit i už posouzené“). Ve Streamlitu nový režim **Historie** s hledáním a filtrem podle verdiktu a KÚ. Klik na řádek otevře celý detail posouzení. (ADR 012)
- **Další LLM backend přes OpenRouter.** Napřed jen Qwen, hned potom obecně libovolný model přes OpenRouter. Ve Streamlitu výběr „Jak volat AI“: Claude přes předplatné, Claude přes OpenRouter, levný Qwen, vlastní model. Qwen nevidí obrázky, takže nedostane ortofoto. (ADR 011)
- **Prompt přepsán z „investor drží půdu“ na „výkup a přeprodej“.** Viagem pozemky dlouhodobě nedrží, vykupuje a prodává dál. Hodnota parcely je tedy v tom, kdo ji koupí: uživatel v LPIS, sousedé, developer. Malá výměra nebo úzký pruh už samy nevedou na `NEZAJEM`. Nový eval case 16 (zahrada mezi zahradami). Detail v ITERACE v3, rozhodnutí v ADR 013, které nahrazuje ADR 001.

### 28. 11. Seznam parcel z CSV a vzhled
- **CSV jako druhý zdroj pro hromadné posouzení** (ADR 014). Výkupčí často má konkrétní seznam (z nabídky, od kolegy, z jiného hledání), ne celé KÚ. Sloupce `ku;parcela`, parcely mohou být z více KÚ, max. 500 řádků. Řádky, které nejde posoudit (neplatné číslo, nenalezená parcela, PK/EN, duplicita), appka vypíše s důvodem. Zbytek jde stejnou cestou jako parcely z KÚ. Kód `src/viagem/parcel_csv.py`, testy `tests/test_parcel_csv.py`.
- **Vzhled podle viagem.cz:** barva, písmo Red Hat (náhrada firemního fontu), barevná karta verdiktu.

### 30. 11. Demo na webu a dva kroky hromadného posouzení
- **Demo režim pro Streamlit Cloud** (ADR 015). Appku chci ukázat bez instalace. Na cloudu není `claude`, takže jen OpenRouter. Demo je za heslem a má limit běhů LLM na relaci i celkem, aby veřejný odkaz neprojedl kredit. Historie je v demu schovaná. Kód `app/demo.py`, testy `tests/test_demo.py`.
- **Hromadné posouzení i v demu.** Každá parcela v dávce se počítá jako jeden běh LLM v limitu.
- **Hromadné posouzení ve dvou ručních krocích** (ADR 016):
  1. **Krok 1, bez LLM:** stáhne fakta z registrů a vyhodnotí tvrdá pravidla. Vyřadí se parcely s plombou a parcely, o kterých rozhodla pravidla (parcela neexistuje, katastr nedostupný). Stojí jen čas.
  2. **Krok 2, LLM:** pošle jen parcely, které krokem 1 prošly a které nechám zaškrtnuté. Před spuštěním ukáže odhad ceny a času.

  Proč: dřív se fakta i LLM pouštěly najednou a cenu jsem znal jen odhadem z počtu parcel před filtrem. Teď LLM platím jen za parcely, o kterých nerozhodla pravidla, a před placeným krokem vidím, co přesně posílám. V demu se do limitu počítá až krok 2.
- Dev Container (`.devcontainer/`) pro otevření v GitHub Codespaces.
