"""Deterministická pravidla. Rozhoduje kód, LLM je nesmí přebít (ADR 004).

Každé pravidlo může:
  - přidat tvrdý flag (vždy ve výstupu),
  - nastavit strop verdiktu (LLM nesmí dát lepší),
  - ukončit vyhodnocení bez LLM (short-circuit), když není co hodnotit.
"""

from __future__ import annotations

from pydantic import BaseModel

from .models import FactSheet
from .schema import VERDICT_ORDER


class HardFlag(BaseModel):
    code: str
    severity: str
    message: str
    fact_refs: list[str]
    verdict_cap: str | None = None  # nejlepší povolený verdikt


class RuleOutcome(BaseModel):
    flags: list[HardFlag] = []
    short_circuit: str | None = None  # důvod, proč LLM nevolat

    @property
    def verdict_cap(self) -> str | None:
        caps = [f.verdict_cap for f in self.flags if f.verdict_cap]
        return max(caps, key=VERDICT_ORDER.index) if caps else None


def _list_hits(fs: FactSheet, fid: str) -> list[dict]:
    v = fs.value(fid)
    return v if isinstance(v, list) else []


def bulk_exclusion(fs: FactSheet) -> str | None:
    """Důvod, proč parcelu v hromadném běhu vyřadit ještě před LLM (neviabilní)."""
    plomby = fs.value("kn.plomby")
    if isinstance(plomby, list) and plomby:
        return f"plomba ({', '.join(plomby)})"
    return None


def evaluate(fs: FactSheet) -> RuleOutcome:
    out = RuleOutcome()
    add = out.flags.append

    kn_exists = fs.value("kn.existuje")
    map_exists = fs.value("mapa.existuje")
    is_ze = "zjednodušené" in str(fs.value("kn.typ_parcely", ""))

    # --- existence ---
    if kn_exists is False or (kn_exists is None and map_exists is False and fs.source_status("api_kn") != "error"):
        add(HardFlag(code="PARCELA_NEEXISTUJE", severity="vysoka",
                     message="Parcela nebyla v katastru nalezena (zkontroluj KÚ, číslo a typ parcely: st./PK/EN).",
                     fact_refs=[f for f in ("kn.existuje", "mapa.existuje") if fs.fact(f)]))
        out.short_circuit = "parcela neexistuje"
        return out
    if map_exists is None and not is_ze and fs.source_status("cuzk_wfs") == "error" and fs.source_status("api_kn") in ("error", "skipped"):
        out.short_circuit = "katastr nedostupný – nelze ověřit ani existenci parcely"
        add(HardFlag(code="KATASTR_NEDOSTUPNY", severity="vysoka", message="ČÚZK služby nedostupné.", fact_refs=[]))
        return out

    # --- evidence ---
    if is_ze or (kn_exists and map_exists is False):
        add(HardFlag(code="BEZ_GEOMETRIE", severity="stredni",
                     message="Parcela nemá geometrii v katastrální mapě (zjednodušená evidence). Prostorové analýzy chybí; nutné určit polohu (GP/identifikace parcel).",
                     fact_refs=["kn.typ_parcely"], verdict_cap="PROVERIT"))

    # --- právní ---
    plomby = fs.value("kn.plomby")
    if isinstance(plomby, list) and plomby:
        add(HardFlag(code="PLOMBA", severity="vysoka",
                     message=f"Na parcele probíhá řízení ({', '.join(plomby)}). Před jednáním ověřit předmět řízení.",
                     fact_refs=["kn.plomby"], verdict_cap="PROVERIT"))

    # --- záplavy ---
    az = fs.value("zaplavy.aktivni_zona_pct") or 0
    if az >= 5:
        add(HardFlag(code="AKTIVNI_ZONA_ZAPLAV", severity="vysoka",
                     message=f"{az} % parcely leží v aktivní zóně záplavového území.",
                     fact_refs=["zaplavy.aktivni_zona_pct"], verdict_cap="PROVERIT"))

    # --- ochrana přírody ---
    for h in _list_hits(fs, "ochrana.mzchu"):
        if h.get("prekryv_pct", 0) >= 5:
            add(HardFlag(code="MZCHU", severity="vysoka",
                         message=f"Parcela v maloplošném ZCHÚ: {h['nazev']} ({h['prekryv_pct']} %). Hospodaření zásadně omezeno.",
                         fact_refs=["ochrana.mzchu"], verdict_cap="PROVERIT"))
    for h in _list_hits(fs, "ochrana.vzchu_zona"):
        name = h.get("nazev", "")
        if (" zóna I" in name or name.endswith("zóna 1") or "zóna I " in name) and h.get("prekryv_pct", 0) >= 5:
            add(HardFlag(code="VZCHU_ZONA_I", severity="vysoka", message=f"I. zóna VZCHÚ: {name}.",
                         fact_refs=["ochrana.vzchu_zona"], verdict_cap="PROVERIT"))

    # --- přístup a tvar (informativní, bez stropu – rozhoduje kontext) ---
    if fs.value("pristup.komunikace") is False:
        add(HardFlag(code="BEZ_PRISTUPU_Z_KOMUNIKACE", severity="nizka",
                     message="Parcela podle katastru nesousedí s žádnou komunikací. U polí uvnitř honu běžné (přístup přes sousední pozemky), "
                             "ale právně jde o pozemek bez zajištěného přístupu – relevantní hlavně při samostatném prodeji nebo změně uživatele.",
                     fact_refs=["pristup.komunikace", "okoli.sousede_dle_vyuziti_m"]))
    if fs.value("tvar.uzky_pruh") is True:
        add(HardFlag(code="UZKY_PRUH", severity="stredni",
                     message=f"Úzký pruh (efektivní šířka {fs.value('tvar.efektivni_sirka_m')} m).", fact_refs=["tvar.efektivni_sirka_m"]))
    if fs.fact("kontrola.rozpor_vymery"):
        add(HardFlag(code="ROZPOR_VYMERY", severity="nizka", message="Výměra v KN a v mapě se liší.", fact_refs=["kontrola.rozpor_vymery"]))

    # --- chybějící zdroje ---
    failed = [s.source for s in fs.sources if s.status == "error"]
    if failed:
        add(HardFlag(code="VYPADEK_ZDROJE", severity="stredni",
                     message=f"Zdroje nedostupné: {', '.join(failed)}. Vyhodnocení je neúplné.", fact_refs=[],
                     verdict_cap="PROVERIT"))
    return out


def enforce(verdict: str, outcome: RuleOutcome) -> tuple[str, str | None]:
    """Vrátí (finální verdikt, důvod přepisu)."""
    cap = outcome.verdict_cap
    if verdict in VERDICT_ORDER and cap and VERDICT_ORDER.index(verdict) < VERDICT_ORDER.index(cap):
        reasons = [f.code for f in outcome.flags if f.verdict_cap]
        return cap, f"LLM navrhlo {verdict}, tvrdá pravidla ({', '.join(reasons)}) povolují nejvýše {cap}"
    return verdict, None
