"""Výstupní schéma vyhodnocení. Z něj se generuje JSON schema pro structured output LLM."""

from __future__ import annotations

from typing import Literal

from pydantic import BaseModel, ConfigDict, Field

Verdict = Literal["ZAJEM", "PROVERIT", "NEZAJEM", "NELZE_POSOUDIT"]
Severity = Literal["vysoka", "stredni", "nizka"]
ScoreValue = Literal[1, 2, 3, 4, 5]

# pořadí od nejlepšího – pro vynucení stropů z tvrdých pravidel
VERDICT_ORDER: list[str] = ["ZAJEM", "PROVERIT", "NEZAJEM"]


class _Strict(BaseModel):
    model_config = ConfigDict(extra="forbid")


class Score(_Strict):
    value: ScoreValue | None = Field(description="1–5 dle rubriky; null jen když chybí data pro odhad")
    rationale: str = Field(description="1–2 věty, proč")
    fact_refs: list[str] = Field(description="ID faktů, o které se skóre opírá")


class Scores(_Strict):
    produkce: Score = Field(description="Produkční kvalita půdy / lesa")
    obhospodarovatelnost: Score = Field(description="Využitelnost pro kupce: obhospodařování, tvar, velikost, přístup")
    pravni_cistota: Score = Field(description="Plomby, ochrana, typ evidence; vlastnictví a břemena nejsou ve vstupu")
    omezeni: Score = Field(description="Příroda, záplavy, eroze – 5 = bez omezení")
    upside: Score = Field(description="Potenciál přeprodeje nad zemědělskou cenu")


class Risk(_Strict):
    code: str = Field(description="Krátký kód VELKYMI_PISMENY, např. ZAPLAVY_Q100, NATURA, BEZ_PRISTUPU")
    severity: Severity
    description: str
    fact_refs: list[str]


class Opportunity(_Strict):
    description: str
    fact_refs: list[str]


class DataGap(_Strict):
    what: str
    why_it_matters: str
    how_to_obtain: str


class Assessment(_Strict):
    summary: str = Field(description="2–3 věty pro výkupčího: co to je, kdo ji koupí a proč verdikt")
    parcel_category: Literal[
        "orna_puda", "trvaly_travni_porost", "lesni_pozemek", "sad_vinice_chmelnice", "zahrada",
        "vodni_plocha", "ostatni_plocha", "zastavena_plocha", "nezname",
    ]
    actual_use_observed: str = Field(description="Co je na pozemku podle ortofota/LPIS ve skutečnosti; 'nelze ověřit' pokud chybí podklad")
    fit_with_profile: Literal["v_profilu", "castecne", "mimo_profil"] = Field(description="Shoda s výkupním profilem Viagem (zemědělská a lesní půda, zahrady, pozemky u zástavby)")
    scores: Scores
    risks: list[Risk]
    opportunities: list[Opportunity]
    data_gaps: list[DataGap]
    verdict: Verdict
    confidence: Literal["vysoka", "stredni", "nizka"]
    next_steps: list[str] = Field(description="Konkrétní kroky před výkupem, max 5")


def json_schema() -> dict:
    return Assessment.model_json_schema()
