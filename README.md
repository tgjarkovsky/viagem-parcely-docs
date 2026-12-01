# Viagem: AI posouzení parcel

Nástroj pro výkupčí pozemků. Zadáš katastrální území a číslo parcely (nebo celé KÚ, nebo seznam parcel). Nástroj sám stáhne data z veřejných registrů, vyhodnotí tvrdá pravidla a LLM nad tím sestaví strukturované vyhodnocení: stojí za to oslovit vlastníka s nabídkou výkupu, a kdo parcelu koupí dál?

```
KÚ + parcela ─► fetchery (ČÚZK, API KN, BPEJ, LPIS, AOPK, VÚV, ortofoto)
             ─► fact sheet (fakta s ID a provenance, stav každého zdroje)
             ─► tvrdá pravidla v kódu (flagy, strop verdiktu)
             ─► LLM (JSON schéma + ortofoto) ─► vyhodnocení
```

Vzniklo jako interview úloha pro Viagem a.s. (AI konzultant) a potom jsem to rozšířil na pracovní nástroj s hromadným posouzením.

Tento repozitář obsahuje dokumentaci postupu, prompt, schéma výstupu, pravidla a testovací sadu. Zdrojový kód (fetchery, orchestrace, webové rozhraní) je v samostatném neveřejném repozitáři. Názvy souborů jako `bulk.py` nebo `store.py` v dokumentaci odkazují tam. Kód můžu poskytnout na vyžádání.

## Dokumentace

| Soubor | Co v něm je |
|---|---|
| [docs/POSTUP.md](docs/POSTUP.md) | **Začni tady.** Jak projekt vznikal krok po kroku, obě fáze, co a proč |
| [docs/ROZHODNUTI.md](docs/ROZHODNUTI.md) | Rozhodnutí (ADR 001–016): kontext, možnosti, volba, důsledky |
| [docs/ITERACE.md](docs/ITERACE.md) | Iterace promptu v0–v3 a výsledky evalů |
| [docs/REFLEXE.md](docs/REFLEXE.md) | Co funguje, kde to selhává, co bych dělal dál |
| [docs/ZDROJE.md](docs/ZDROJE.md) | Datové zdroje a endpointy |

## Co kde je

| Část | Soubor |
|---|---|
| Prompt (aktuální v3) | [`prompts/system_prompt.md`](prompts/system_prompt.md) |
| Schéma výstupu | [`kod/schema.py`](kod/schema.py) |
| Tvrdá pravidla (flagy, strop verdiktu, vyřazení plomb v hromadném režimu) | [`kod/rules.py`](kod/rules.py) |
| Test cases: vstupy a aserce | [`evals/cases.yaml`](evals/cases.yaml), hold-out [`evals/holdout.yaml`](evals/holdout.yaml) |
| Test cases: zamrazené vstupy | `evals/cases/*/factsheet.json` |
| Test cases: skutečné výstupy a reporty | `evals/runs/*/` (`report.md` v každém běhu) |

`kod/schema.py` a `kod/rules.py` jsou vytažené z většího projektu a samy o sobě nejdou spustit (`rules.py` importuje datové modely, které tu nejsou). Slouží ke čtení.

Ortofoto výřezy k testovacím případům jsem vynechal kvůli velikosti (asi 25 MB). Factsheet každého případu je kompletní.

## Princip

- **Prompt je krátký, práce je v kontextu.** Model dostává ověřená fakta s ID a provenance, musí na ně odkazovat a výstup je vynucený JSON schématem.
- **Co jde spočítat, počítá kód** (GIS průniky, tvar, přístup). Co je nepřípustné (aktivní zóna, MZCHÚ, plomba, výpadek zdroje), rozhodují pravidla a model je nepřebije.
- **Chybějící data se nehádají.** Výpadek zdroje se ve výstupu objeví jako `data_gaps` a jako strop verdiktu.
- **Výkup a přeprodej.** Viagem pozemky nedrží, vykupuje a prodává dál. Hodnota parcely je v tom, kdo ji koupí: uživatel v LPIS, sousedé, developer (ADR 013).

## Co nástroj umí

- **Jedna parcela:** KÚ a číslo parcely → vyhodnocení s verdiktem, odůvodněním s odkazy na fakta a seznamem chybějících dat.
- **Hromadně:** celé KÚ nebo seznam parcel z CSV, filtr (druh pozemku, bez stavby, výměra) a dva ručně spouštěné kroky. Krok 1 stáhne fakta a vyřadí parcely s plombou a ty, o kterých rozhodla pravidla, bez LLM. Krok 2 pošle na LLM jen parcely, které prošly, s odhadem ceny a času předem.
- **Historie:** posouzené parcely v SQLite, při dalším běhu se přeskočí.
- **Volba modelu:** Claude přes předplatné, nebo libovolný model přes OpenRouter (levný Qwen bez ortofota).
- **Demo** na Streamlit Cloudu za heslem a s limitem běhů.

## Výsledky evalů

Detail v [`docs/ITERACE.md`](docs/ITERACE.md).

| Prompt | Sada | Aserce | Shoda verdiktu |
|---|---|---|---|
| v0 `a73a7854` | 15 × 3 | 41/45 | 12/15 |
| v1 `8f0da3ad` | 15 × 3 | 45/45 | 14/15 |
| v2 `5539bebe` | 15 × 2 | 30/30 | 14/15 |
| v2 `5539bebe` | hold-out 6 × 3 | 18/18 | 6/6 |
| v3 `bfd25059` (výkup a přeprodej) | 7 dotčených × 1 | 7/7 | – |

Asercí je víc než verdiktů, protože kontrolují i citace faktů, tvrdé flagy a práci s chybějícími daty. Sadu i aserce psal stejný autor, proto je tu hold-out z parcel, které prompt při ladění neviděl. Celou sadu a hold-out s promptem v3 je ještě potřeba pustit.

## Známá omezení

Detail v [`docs/REFLEXE.md`](docs/REFLEXE.md).

- Vlastníci, podíly, břemena, zástavy, pacht a územní plán nejsou ve vstupu. Výstup je proto předvýběr k oslovení vlastníka, ne due diligence.
- Evaly běžely bez API KN a jen s Claude Sonnet. Parcely zjednodušené evidence (PK/EN) a plomby jsou ošetřené v pravidlech, ale proti skutečné parcele neotestované. Levné modely přes OpenRouter nejsou evaluované.
- Prahy (aktivní zóna, úzký pruh, přístup) jsou moje volby a měla by je potvrdit Viagem.
