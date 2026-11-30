# Eval report

2026-11-23 19:58 · prompt `a73a7854` · 45 běhů

| Case | Verdikty | Shoda verdiktu | Rozptyl skóre (max-min) | Aserce OK | Selhání |
|---|---|---|---|---|---|
| 01_orna_happy | {'PROVERIT': 2, 'ZAJEM': 1} | 67% | obhos:1 | 3/3 |  |
| 02_ttp_vysocina | {'PROVERIT': 3} | 100% | obhos:1, omeze:1 | 3/3 |  |
| 03_les_velky | {'PROVERIT': 3} | 100% | upsid:1 | 3/3 |  |
| 04_les_v_npp | {'PROVERIT': 3} | 100% | produ:1, pravn:1 | 2/3 | risk CHYBI_API_KN bez fact_refs |
| 05_ttp_natura_evl | {'PROVERIT': 3} | 100% | obhos:1 | 3/3 |  |
| 06_orna_chko | {'PROVERIT': 3} | 100% | 0 | 3/3 |  |
| 07_aktivni_zona | {'PROVERIT': 2, 'NEZAJEM': 1} | 67% | 0 | 3/3 |  |
| 08_q100_ttp_praha | {'PROVERIT': 3} | 100% | produ:1, pravn:1, upsid:1 | 2/3 | risk CHYBI_API_KN bez fact_refs |
| 09_uzky_pruh | {'NEZAJEM': 3} | 100% | produ:1 | 2/3 | risk CHYBI_API_KN bez fact_refs |
| 10_rozpor_kn_realita | {'PROVERIT': 3} | 100% | 0 | 3/3 |  |
| 11_zastavena_plocha | {'NEZAJEM': 3} | 100% | 0 | 3/3 |  |
| 12_silnice | {'NEZAJEM': 3} | 100% | pravn:1, omeze:1 | 3/3 | neplatné ref: stav_zdroju.api_kn |
| 13_neexistuje | {'NELZE_POSOUDIT': 3} | 100% | 0 | 3/3 |  |
| 14_stavebni_st | {'NEZAJEM': 3} | 100% | upsid:2 | 3/3 |  |
| 15_vypadek_lpis_aopk | {'PROVERIT': 3} | 100% | obhos:1, upsid:1 | 2/3 | risk CHYBI_API_KN bez fact_refs; risk VYPADEK_AOPK bez fact_refs; risk VYPADEK_LPIS bez fact_refs |

**Celkem aserce OK: 41/45**
Průměrná doba: 32 s · Ekvivalent ceny API: 2.72 USD