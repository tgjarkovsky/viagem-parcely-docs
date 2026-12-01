# Iterace (prompt, schéma, pravidla, data)

Každá iterace: **co jsem změnil → proč (jaké selhání to řeší) → jak se to projevilo v evalu**.
Verze promptu = prvních 8 znaků SHA-256 souboru `prompts/system_prompt.md` (je v `meta.prompt_version` každého výstupu).

## v0 – baseline (`a73a7854`)
- Systémový prompt: role, kontrakt vstupu (fakta s ID a stavem zdrojů, tvrdé flagy, ortofoto), 6 pravidel, ukotvená rubrika skóre 1–5, definice verdiktů.
- Schéma: `Assessment` (pydantic → JSON schema → `claude -p --json-schema`).
- Pravidla v kódu: neexistující parcela (bez LLM), bez geometrie, plomba, aktivní zóna, MZCHÚ, I. zóna VZCHÚ, výpadek zdroje (strop PROVĚŘIT), přístup a úzký pruh (informativně).
- První běh (Břežany II 1500, bez API KN): PROVĚŘIT. Model z ortofota sám odhalil, že orná půda I. třídy není obdělávaná a není v LPIS. To je přesně ten typ rozporu, který registry samy nezachytí.

## v0.1 – opravy deterministické vrstvy (nalezeno při zamrazování test cases, ještě před LLM)
Zamrazení 15 fact sheetů odhalilo tři chyby v **mém kódu**, ne v modelu:
1. **BPEJ u nezemědělské půdy.** Záložní průnik s mapou BPEJ přiřadil třídu ochrany I zastavěné ploše, silnici i lesu (mapa BPEJ pokrývá celé území, BPEJ se ale vede jen u ZPF). Model by pak „věděl“, že silnice je nejkvalitnější půda. → Záloha jen pro druhy pozemku ZPF.
2. **Úzký pruh u stavebních parcel a silnic.** Šířka < 20 m je u silnice nebo domu normální. → Hodnotí se jen u zemědělských a lesních pozemků.
3. **„Bez přístupu“ u běžného 3 ha pole v honu.** Pole se typicky obhospodařují přes sousední pozemky a nesousedí se silnicí. Flag je fakticky pravdivý (právně nezajištěný přístup), ale závažnost „střední“ by vedla k přehnaným rizikům. → Závažnost nízká a vysvětlení kontextu přímo ve flagu.

Poučení: nejvíc chyb, které by se projevily jako „halucinace modelu“, ve skutečnosti vzniká ve vstupních datech. Proto hodnotím i fact sheet, nejen výstup LLM.

## Baseline eval v0 (`a73a7854`), 15 cases × 3 běhy
**41/45 asercí OK**, průměrně 32 s na běh, ekvivalent 2,72 USD. Report: `evals/runs/20261123-195225_a73a7854/report.md`.

Zjištění:
1. **Všechna 4 selhání mají stejnou příčinu:** model dává „chybí API KN“ / „výpadek LPIS“ do `risks`, a to bez `fact_refs`, protože na chybějící zdroj nemá co citovat. V jednom běhu si vymyslel ID `stav_zdroju.api_kn`.
2. **Nízká rozlišovací schopnost:** 10 z 15 cases končí PROVĚŘIT. Happy path (3,3 ha orné I. třídy v LPIS) dopadl 2× PROVĚŘIT a 1× ZÁJEM. Model bere standardní due diligence (LV, břemena, ÚP, které ve vstupu nikdy nejsou) jako důvod k prověření. Pak by PROVĚŘIT byl skoro vždy a verdikt by neměl informační hodnotu.
3. Hraniční případ 07 (malá orná, 17 % v aktivní zóně, úzký pruh): 2× PROVĚŘIT, 1× NEZÁJEM. Obojí obhajitelné (strop je PROVĚŘIT). Zatím nechávám.
4. Tvrdé flagy sedí ve 100 % běhů a pravidla nikdy nemusela verdikt přepisovat.

## v1 – sémantika verdiktu a chybějící data (`see meta.prompt_version`)
Změny:
- **Verdikt definován otázkou** „Stojí za to oslovit vlastníka?“. Standardní due diligence výslovně verdikt nemění. PROVĚŘIT vyžaduje *konkrétní* zjištění nebo *konkrétní* chybějící údaj, který může verdikt otočit.
- **Chybějící data nejsou riziko:** patří do `data_gaps` a `confidence`.
- Zdroje ve vstupu dostaly ID `zdroj.<klíč>`, aby šlo citovat i nedostupný zdroj (místo vymýšlení ID).
- Eval: nová obecná aserce „chybějící data jako risk“ a validní reference zahrnují `zdroj.*`.

Proč nejde o kosmetiku: mění se **definice výstupu**, ne formulace. Selhání nebylo v tom, že by model nerozuměl. Zadání nerozlišovalo dvě různé věci (nejistotu dat vs. vlastnost parcely).

**Výsledek v1 (`8f0da3ad`), 15 × 3:** **45/45 asercí OK.** Shoda verdiktu 100 % u 14/15 cases (v0: 12/15). Rozložení verdiktů ZÁJEM 2 / PROVĚŘIT 6 / NEZÁJEM 6 / NELZE 1 (v0: 1/10/3/1 v modu). Report: `evals/runs/20261123-195903_8f0da3ad/report.md`.
- Happy path je teď stabilně ZÁJEM a velký les také (model správně uvádí Q20 na okraji jako riziko, ne jako stopku).
- Les v NPP Klokočka a malá orná v aktivní zóně přešly na NEZÁJEM (strop pravidel je PROVĚŘIT, horší verdikt je povolený).
- Zbývá nestabilní 09 (úzký pruh 728 m², celý v aktivní zóně): 1× PROVĚŘIT, 2× NEZÁJEM. Hraniční ekonomika: malý kus bez přístupu je cenný jen jako doplněk sousedních pozemků Viagem, a ta data nemám (viz reflexe).

**Riziko overfittingu:** aserce i prompt jsem psal já a ladil na stejných 15 cases. Proto následuje hold-out běh na nových náhodných parcelách, které prompt nikdy neviděl.

## Hold-out v1: 6 náhodných parcel z celé ČR (nikdy neviděné při ladění), 2 běhy
12/12 invariantů OK a shoda verdiktu 5/6. Ruční kontrola výstupů ale našla to, co automatické aserce nezachytí:
- **H6 (Hašlovice, 12,8 ha, slabá půda)**: 1× ZÁJEM, 1× PROVĚŘIT. Příčinou je můj prompt: pravidlo 3 („rozpor registrů = riziko“) nerozlišuje váhu. KN vede ornou, LPIS má 24 % jako TTP. To je v praxi velmi běžné (KN se při změně kultury neaktualizuje), a přesto to jeden běh vzal jako důvod k PROVĚŘIT.
- **H5 (polní cesta 1,26 km rozoraná družstvem)**: NEZÁJEM a správně odhalený rozpor KN vs LPIS. V pořádku.
- **UI chyba (moje):** tabulka ukazovala „nejpřísnější třídu ochrany“ (I), přestože 76 % výměry je třída V. Je to zavádějící souhrn, takže teď UI ukazuje rozložení tříd.

## v2 – váha rozporů mezi registry
- Pravidlo 3 rozděleno na **podstatný rozpor** (nikdo neobhospodařuje, zástavba/les na ortofotu → PROVĚŘIT) a **běžný rozdíl** (orná ↔ TTP, meze → nízké riziko, verdikt nemění).

**Výsledek v2 (`5539bebe`):** hlavní sada 30/30 (15 × 2), hold-out 18/18 (6 × 3). H6 je teď stabilně ZÁJEM 3/3 a hold-out má shodu verdiktu 6/6.
Jediná zbývající nestabilita: 08 (TTP v Praze, 62 % v aktivní zóně) 1× PROVĚŘIT, 1× NEZÁJEM. Strop pravidel je PROVĚŘIT a obě odpovědi jsou obhajitelné. Pevnější hranici by dal jen další tvrdý práh (např. aktivní zóna > 50 % → NEZÁJEM), ale to je obchodní rozhodnutí Viagem, ne moje (viz reflexe).
Skóre kolísají o ±1 bod u 1–3 oblastí v polovině cases. Verdikt to nemění, ale je to další kandidát na přesun do kódu (např. `produkce` je čistá funkce BPEJ).

## v3 – výkup a přeprodej (`bfd25059`, 25. 11.)
Změna zadání, ne oprava chyby: Viagem pozemky dlouhodobě nedrží, vykupuje je a prodává dál (ADR 013). Prompt v0–v2 hodnotil optikou investora, který půdu drží, a proto odmítal parcely, které Viagem chce: úzký pruh, který obhospodařuje uživatel sousedního bloku, nebo zahradu mezi zahradami.

Změny:
- **Profil** rozšířen o zahrady a pozemky na okraji zástavby.
- **Hodnota = kdo pozemek koupí:** uživatel v LPIS (pachtýř), sousedé, developer nebo obec. Malá výměra, úzký pruh a chybějící přístup samy o sobě nejsou důvod k `NEZAJEM`, jen když parcela nemá zjevného kupce.
- **Pacht** je pro Viagem plus, protože pachtýř je první kandidát na koupi (dřív „výnos z pachtu“).
- **Rubrika:** `obhospodarovatelnost` = využitelnost pro kupce, `upside` = potenciál přeprodeje nad zemědělskou cenu (nově stupeň 4 pro hranu zastavěného území s přístupem).
- **Summary** musí jmenovat pravděpodobného kupce. Stejně upravené popisy polí ve schématu.

Eval:
- Case 09 (úzký pruh 728 m², z 98 % v bloku 47 ha) má nově očekávaný verdikt `ZAJEM`/`PROVERIT` a zmínku o LPIS (dřív `PROVERIT`/`NEZAJEM`).
- Nový case 16: zahrada 153 m² mezi zahradami a zástavbou, bez přístupu, mimo LPIS. Očekávání `ZAJEM`/`PROVERIT`, kategorie zahrada, v profilu.
- Běh na 7 dotčených cases po 1 běhu: mezikrok `97af913d` 7/7, finální `bfd25059` 7/7 (`evals/runs/20261125-170159_bfd25059/report.md`). Case 09 dopadl `PROVERIT`, case 16 `ZAJEM`.

**Co chybí:** celá sada a hold-out s v3 neběžely a 1 běh na case neříká nic o stabilitě. Výsledky v0–v2 v tabulkách výše platí pro starý prompt.
