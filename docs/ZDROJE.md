# Datové zdroje (ověřeno 2026-11-23)

Všechny souřadnice jsou v S-JTSK / Křovák East North (EPSG:5514).

| Zdroj | Endpoint | Co z něj bereme | Klíč | Poznámky |
|---|---|---|---|---|
| ČÚZK INSPIRE CPX WFS | `https://services.cuzk.gov.cz/wfs/inspire-cpx-wfs.asp` | geometrie, výměra, druh pozemku (`landType`), způsob využití (`landUse`), sousední parcely | ne | Stored queries `GetParcel(UPPER_ZONING_ID, TEXT)`, `GetNeighbourParcels`, `GetZoningByName`. **Jen parcely KN s digitální mapou**, parcely ZE (PK/EN) tu nejsou. |
| ČÚZK REST API KN | `https://api-kn.cuzk.gov.cz/api/v1/Parcely/Vyhledani` | typ parcely (KN/ZE), druh pozemku, způsob využití, LV, **způsoby ochrany, BPEJ s výměrami, plomby (řízení)**, stavba, právo stavby | ano (`ApiKey` hlavička) | Spec: `/swagger/v1.0/swagger.json`. **Nevrací vlastníky, věcná břemena ani zástavy.** |
| VÚMOP eKatalog BPEJ | `https://bpej.vumop.cz/<kód>` | třída ochrany ZPF (I–V), základní cena Kč/m², bodová výnosnost | ne | HTML stránka, parsujeme regexem a ukládáme do cache. |
| eAGRI LPIS WFS | `https://mze.gov.cz/public/app/wms/plpis_wfs.fcgi` | díly půdních bloků (`LPIS_DPB_UCINNE`): kultura, uživatel, režim, eroze; `BPEJ_WFS` jako záloha | ne | `eagri.cz` přesměrovává (302) na `mze.gov.cz`. GeoJSON jen pro DPB. Limit 7 500 záznamů. |
| AOPK ArcGIS | `https://gis.nature.cz/arcgis/rest/services/UzemniOchrana/{ChranUzemi,Natura2000}/MapServer` | VZCHÚ (3) a zonace (2), MZCHÚ (0) a OP (1); Natura PO (0), EVL (1) | ne | ArcGIS `query` s polygonem. |
| VÚV ISVS voda | `https://ags.vuv.cz/arcgis/rest/services/isvs_voda/isvs_voda/MapServer` | záplavová území: aktivní zóna (11), Q500 (12), Q100 (13), Q20 (14), Q5 (15) | ne | |
| ČÚZK Ortofoto | `https://ags.cuzk.gov.cz/arcgis1/rest/services/ORTOFOTO/MapServer/export` | PNG výřez pro vizuální posouzení | ne | Hranici parcely dokreslujeme sami. |
| ČÚZK číselníky | `https://services.cuzk.gov.cz/registry/codelist/{LandTypeValue,LandUseValue}` | překlad kódů na české názvy | ne | Uloženo v `src/viagem/data/`. |

## Mimo rozsah (vědomě)
- **Územní plány:** NGÚP v jednotném standardu je teprve v náběhu a jinak jde o desítky krajských a obecních portálů.
- **Vlastnictví, břemena, zástavy:** jsou jen v placeném dálkovém přístupu nebo na Nahlížení do KN (s CAPTCHA).
- **ÚHÚL (lesní hospodářské plány):** veřejný endpoint jsem nenašel; lesní pozemek poznáme z KN (druh pozemku a ochrana PUPFL).
- **Cenové údaje ČÚZK, ČGS (poddolování, sesuvy), SEKM, NPÚ, ochranná pásma sítí.**
