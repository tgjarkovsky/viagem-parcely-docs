# Viagem: AI posouzení parcel

Interview úloha pro Viagem a.s. (AI konzultant). Uživatel zadá katastrální území a číslo parcely. Nástroj stáhne data z veřejných registrů, v kódu vyhodnotí tvrdá pravidla a LLM nad ověřenými fakty sestaví strukturované posouzení pro rozhodnutí o výkupu.

Tento repozitář obsahuje prompt, schéma výstupu, pravidla, testovací sadu a dokumentaci. Zdrojový kód (fetchery, orchestrace, webové rozhraní) v něm není. Funkční demo je dostupné samostatně, odkaz je v e-mailu k odevzdání. Kód můžu poskytnout na vyžádání.

```
KÚ + parcela ─► fetchery (ČÚZK, API KN, BPEJ, LPIS, AOPK, VÚV, ortofoto)
             ─► fact sheet (fakta s ID a provenance, stav každého zdroje)
             ─► tvrdá pravidla v kódu (flagy, strop verdiktu)
             ─► LLM (JSON schema + ortofoto) ─► posouzení
```

## Co kde je

| Požadavek zadání | Soubor |
|---|---|
| Finální prompt | [`prompts/system_prompt.md`](prompts/system_prompt.md) |
| Schéma výstupu | [`kod/schema.py`](kod/schema.py) |
| Tvrdá pravidla (flagy, strop verdiktu) | [`kod/rules.py`](kod/rules.py) |
| Test cases: vstupy a aserce | [`evals/cases.yaml`](evals/cases.yaml), hold-out [`evals/holdout.yaml`](evals/holdout.yaml) |
| Test cases: zamrazené vstupy | `evals/cases/*/factsheet.json` |
| Test cases: skutečné výstupy a reporty | `evals/runs/*/` (`report.md` v každém běhu) |
| Poznámky k iteracím | [`docs/ITERACE.md`](docs/ITERACE.md) |
| Reflexe | [`docs/REFLEXE.md`](docs/REFLEXE.md) |
| Log rozhodnutí | [`DECISIONS.md`](DECISIONS.md) |
| Datové zdroje | [`docs/ZDROJE.md`](docs/ZDROJE.md) |

`kod/schema.py` a `kod/rules.py` jsou vytažené z většího projektu a samy o sobě nejdou spustit (`rules.py` importuje datové modely, které tu nejsou). Slouží ke čtení.

Ortofoto výřezy k testovacím případům jsem vynechal kvůli velikosti (asi 25 MB). Factsheet každého případu je kompletní.

## Klíčová rozhodnutí

- **Pro koho:** Viagem obchoduje hlavně se zemědělskou a lesní půdou, takže posuzuji optikou investora do půdy.
- **Prompt je krátký, práce je v kontextu.** Model dostává ověřená fakta s ID a provenance, musí na ně odkazovat a výstup je vynucený JSON schématem. Co jde spočítat (GIS průniky, tvar, přístup), počítá kód. Co je nepřípustné (aktivní zóna, MZCHÚ, plomba, výpadek zdroje), rozhodují pravidla a model je nepřebije.
- **Chybějící data se nehádají.** Výpadek zdroje se ve výstupu objeví jako `data_gaps` a jako strop verdiktu.

## Výsledky

Detail v [`docs/ITERACE.md`](docs/ITERACE.md).

| Prompt | Sada | Aserce | Shoda verdiktu |
|---|---|---|---|
| v0 `a73a7854` | 15 × 3 | 41/45 | 12/15 |
| v1 `8f0da3ad` | 15 × 3 | 45/45 | 14/15 |
| v2 `5539bebe` | 15 × 2 | 30/30 | 14/15 |
| v2 `5539bebe` | hold-out 6 × 3 | 18/18 | 6/6 |

Asercí je víc než verdiktů, protože kontrolují i citace faktů, tvrdé flagy a práci s chybějícími daty. Sadu i aserce psal stejný autor, proto je tu hold-out z parcel, které prompt při ladění neviděl.

## Známá omezení

Detail v [`docs/REFLEXE.md`](docs/REFLEXE.md).

- Vlastníci, podíly, břemena, zástavy, pacht a územní plán nejsou ve vstupu. Výstup je proto předvýběr k oslovení vlastníka, ne due diligence.
- Evaly běžely bez API KN. Parcely zjednodušené evidence (PK/EN) a plomby jsou ošetřené v pravidlech, ale proti skutečné parcele neotestované.
- Prahy (aktivní zóna, úzký pruh, přístup) jsou moje volby a měla by je potvrdit Viagem.
