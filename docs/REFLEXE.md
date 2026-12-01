# Reflexe

> Psáno 23. 11. po odevzdání interview úlohy, týká se fáze 1. Co přibylo potom (hromadné posouzení, OpenRouter, historie, demo, prompt na výkup a přeprodej), popisuje [POSTUP.md](POSTUP.md). Body níže, které se tím změnily: optika „investor do půdy“ je nahrazená výkupem a přeprodejem (ADR 013) a hromadný režim pro celé KÚ, zmíněný v části Provoz jako nápad do produkce, už existuje (ADR 010, 016).

## Co jsem postavil a proč takhle

Zadání chtělo prompt a k němu minimální obal. Postavil jsem to obráceně: hlavní práce je v obalu a prompt má 33 řádků. Opírám to o tezi z ADR 002. U současných modelů rozhoduje o spolehlivosti hlavně čtveřice:
- co model dostane (ověřená fakta s ID a provenance),
- co smí vrátit (JSON schéma),
- co rozhodne kód (tvrdá pravidla),
- jak se to měří (evaly s opakovanými běhy a hold-out sadou).

**Jak teze obstála.** Z velké části ano, ale ne celá.
- **Ano:** nejvíc chyb, které by vypadaly jako halucinace modelu, vzniklo v mých vstupních datech (ITERACE v0.1):
  - silnice s třídou ochrany I,
  - úzký pruh u domu,
  - „bez přístupu“ u běžného pole.

  Žádné přeformulování promptu by je neopravilo.
- **Ne úplně:** obě iterace promptu, které měly měřitelný dopad (v1 a v2), byly věcné definice, ne stylistika:
  - co je verdikt,
  - že chybějící data nejsou riziko,
  - jak vážit rozpory mezi registry.

  Prompt tedy pořád hraje roli, jen jako **specifikace rozhodovacích pravidel**, ne jako zaklínadlo. Kde specifikace chyběla, model ji vyplnil rozumně, ale pokaždé jinak. To se projevilo jako nekonzistence, ne jako chyba.

## Výsledky v číslech

| Verze | Sada | Aserce | Shoda verdiktu | Co se změnilo |
|---|---|---|---|---|
| v0 | 15 × 3 | 41/45 | 12/15 | baseline |
| v1 | 15 × 3 | 45/45 | 14/15 | sémantika verdiktu, chybějící data ≠ riziko |
| v1 | hold-out 6 × 2 | 12/12 | 5/6 | (nikdy neviděné parcely) |
| v2 | 15 × 2 | 30/30 | 14/15 | váha rozporů registrů |
| v2 | hold-out 6 × 3 | 18/18 | 6/6 | |

Jeden běh trvá asi 33 s a stojí ekvivalent asi 0,07 USD (Sonnet, s ortofotem).

## Kde to selhává nebo selže

### 1. Data, která nemám, a přitom rozhodují
- **Vlastnictví, spoluvlastnické podíly, věcná břemena, zástavy, exekuce.** Bezplatné API KN je nevrací, jsou jen na LV (placený výpis nebo dálkový přístup). Skóre `pravni_cistota` je proto shora omezené na 4 a každý výstup má v `next_steps` ověření LV. Spoluvlastnictví 1/12 podílů s 12 vlastníky je přitom v praxi častý důvod, proč výkup nedává smysl. Tohle nástroj vůbec nevidí.
- **Územní plán.** Bez něj nejde doložit developerský upside (skóre nikdy 5). Národní geoportál ÚP zatím není kompletní a ÚP jednotlivých obcí mají různé formáty.
- **Pachtovní smlouvy.** LPIS ukazuje, kdo pozemek obhospodařuje, ale ne smlouvu, nájemné ani výpovědní lhůtu.
- **Pozemky, které už Viagem drží.** Ekonomicky asi nejdůležitější faktor u malých parcel: úzký pruh bez přístupu je bezcenný samostatně, ale cenný jako doplněk vlastního honu. Kolísání verdiktů u cases 07 a 09 ve v0 a v1 vznikalo přesně tady. Ve v2 jsou oba stabilně NEZÁJEM, ale to platí jen za předpokladu, že soused není náš. Model správně tuší, že to závisí na kontextu, který nemá.
- **Tržní ceny.** Úřední cena BPEJ je jen orientační a prompt výslovně zakazuje odhadovat tržní cenu.

### 2. Co je implementované, ale v evalu neověřené
- **API KN** (klíč nebyl během práce k dispozici). Všech 21 cases proto běželo přes zálohu: geometrie, druh pozemku a způsob využití z INSPIRE WFS, BPEJ prostorovým průnikem. Neotestované tedy zůstává:
  - parcely **zjednodušené evidence (PK/EN)**: nemají geometrii, takže prostorové vrstvy nejdou spočítat a pravidlo `BEZ_GEOMETRIE` dá strop PROVĚŘIT,
  - **plomby** (probíhající řízení),
  - **způsoby ochrany** z KN.

  Pravidla pro ně existují, ale proti skutečné parcele neběžela. Na pohovoru je to první místo, kde čekám problém.
- **AnthropicBackend** (API místo předplatného) je napsaný podle dokumentace, ale nespuštěný.

### 3. Heuristiky v kódu, které jsou moje volby, ne pravda
- **Přístup:** parcela „má přístup“, když sousedí s parcelou se způsobem využití silnice nebo ostatní komunikace. Heuristika nezná:
  - věcné břemeno cesty,
  - nezapsané polní cesty,
  - přístup přes vlastní sousední pozemky.

  Proto má jen nízkou závažnost.
- **Prahy:** minimální průnik je 5 m² nebo 0,5 %, úzký pruh je efektivní šířka pod 20 m a strop se aktivuje od 5 % aktivní zóny. Jsou to rozumné odhady, ale **měla by je určit Viagem**. Stejně tak otázka z case 08, jestli 62 % v aktivní zóně znamená automaticky NEZÁJEM.
- **Rozpor KN a LPIS** (orná ↔ TTP je běžný rozdíl) je doménová znalost, kterou jsem vložil do promptu. Ověřit by ji měl nákupčí.

### 4. Ortofoto
Model z ortofota správně odhalil:
- neobdělávanou ornou půdu I. třídy (case 10),
- rozoranou polní cestu (H5).

Zároveň:
- **neznám datum snímku** (ČÚZK aktualizuje po dvou letech po pásech),
- u parcel nad zhruba 20 ha rozlišení 900 px nestačí na detail,
- vizuální úsudek modelu neověřuje nic jiného než můj pohled.

Je to užitečný signál „něco nesedí“, ne důkaz.

### 5. Evaly: co dokazují a co ne
- **Aserce i prompt jsem psal já** a ladil na stejných 15 cases. Riziko overfittingu jsem částečně ošetřil hold-out sadou 6 náhodných parcel. Právě tam se ukázala chyba v pravidle 3 (H6), kterou hlavní sada nezachytila.
- **n = 2–3 běhy** na case je málo. „100 % shoda“ znamená 3 ze 3, ne statistickou jistotu.
- Aserce kontrolují **strukturu a hranice** (verdikt v množině, povinné flagy, citace faktů, chybějící data nejsou riziko), ne **kvalitu textu**. Text jsem kontroloval ručně jen u části výstupů.
- **Skóre kolísají o ±1** u části cases. Verdikt to nemění, ale `produkce` je čistá funkce BPEJ a měla by se počítat v kódu, ne modelem.
- **Chybí skutečná ground truth:** jak by o těch parcelách rozhodl zkušený nákupčí Viagem. Bez toho měřím konzistenci a dodržení pravidel, ne správnost.

### 6. Provoz
- **Veřejné registry padají a zpomalují.** LPIS a VÚMOP občas odpovídají desítky sekund. Výpadek se ve výstupu objeví jako `data_gaps` a strop PROVĚŘIT (case 15), takže nevede k vymyšleným údajům. Živé demo na pohovoru ale na těch službách závisí. Proto jsou evaly nad zamrazenými fact sheety.
- **Předplatné Claude** (`claude -p`) je pro osobní nástroj v pořádku, pro produkt nabízený dalším lidem ne. Navíc nejde nastavit vzorkování. Do produkce by šlo Anthropic API s prompt cachingem (systémový prompt je statický) a dávkovým režimem pro celé KÚ.
- **Vstupy, které mohou rozbít UI:**
  - nejednoznačný název KÚ (ošetřeno: chce kód),
  - parcela na hranici KÚ,
  - multipolygony,
  - parcely s desítkami sousedů,
  - neexistující KÚ kód (ošetřeno).

## Co bych udělal s víc časem (podle přínosu)
1. **Ground truth od nákupčích.** 30–50 parcel, o kterých už Viagem rozhodla (koupeno / nekoupeno / proč). Teprve proti tomu má smysl ladit prahy a prompt. Dnešní evaly měří konzistenci, ne užitečnost.
2. **Vrstva pozemků Viagem.** Sousedství s vlastními pozemky je nejsilnější signál u malých parcel, a to jak pro verdikt, tak pro skóre obhospodařovatelnosti.
3. **LV přes dálkový přístup KN.** Vlastníci, podíly, břemena a zástavy. Tím se `pravni_cistota` z odhadu stane faktem a s ním padne i strop 4.
4. **API KN cases:** PK/EN parcela a parcela s plombou. Pak znovu zamrazit fact sheety a pustit eval.
5. **Přesunout do kódu všechno, co je funkcí dat:** skóre `produkce` a `omezeni` a prahy jako konfiguraci, kterou Viagem upraví bez programátora. Model by pak dělal jen syntézu, ortofoto a text.
6. **Další zdroje:**
   - meliorace (odvodnění, důležité pro hodnotu orné),
   - erozní ohroženost a nitrátová zóna z LPIS,
   - SEKM (kontaminace),
   - archiv ortofot (změna využití v čase).
7. **Hodnocení kvality textu** (LLM-as-judge s rubrikou, kalibrovaný na ručně ohodnocených výstupech) a víc běhů na case.

## Čas
Odhad zadání byl 4–8 h. Reálně jsem strávil přibližně 2 h čistého času (18:20 až zhruba 20:30, detail v [POSTUP.md](POSTUP.md)). Kód psal Claude Code. Moje práce byla:
- rozhodnout zaměření (investor do půdy, ne developer),
- vybrat a ověřit zdroje dat,
- určit, co rozhoduje kód a co model,
- vybrat test cases podle typů selhání,
- číst výstupy evalů a rozhodovat, co je chyba promptu, dat nebo kódu.

Rychlost je daná tím, že psaní kódu přestalo být úzké hrdlo. Úzkým hrdlem jsou teď rozhodnutí a jejich ověření. Ta část nástroje, která by v produkci nejvíc potřebovala čas navíc (ground truth, pozemky Viagem, LV), nevyžaduje víc kódu, ale data a lidi z Viagem.
