"""Faithful Python port of web/src/engine/promise.ts.

Ensures the browser UI, FastAPI backend, Guidance Report, Coaching Chat, and
MCP server share the exact same functional nature, lordship, Vipareeta,
upachaya, and natal promise rules (zero drift).
SPDX-License-Identifier: AGPL-3.0-or-later
"""
from __future__ import annotations

from typing import Any

from vedic_toolkit import core as c
from vedic_toolkit.interpretation import functional_nature

PROMISE_THRESHOLD = 0.15
PROMISE_CENTRE = 0.1
PROMISE_WEIGHTS = {
    "role": 0.4,
    "placement": 0.25,
    "dignity": 0.15,
    "strength": 0.15,
    "yogas": 0.1,
    "combust": 0.1,
}

ROLE_VALUE = {"benefic": 0.75, "neutral": 0.0, "malefic": -0.75, "unclassified": 0.0}
DIGNITY_VALUE = {
    "exalted": 1.0,
    "moolatrikona": 0.75,
    "own": 0.75,
    "great_friend": 0.5,
    "friend": 0.25,
    "neutral": 0.0,
    "enemy": -0.25,
    "great_enemy": -0.5,
    "debilitated": -1.0,
}

DUSTHANA = (6, 8, 12)
TRIKONA = (1, 5, 9)
KENDRA = (4, 7, 10)
UPACHAYA_GOOD = (3, 6, 11)
NATURAL_MALEFICS = ("Sun", "Mars", "Saturn", "Rahu", "Ketu")
VIPAREETA_YOGAS = ("Vipareeta_Raaja_base", "Vipareeta_Raaja_ideal", "Harsha", "Sarala", "Vimala")
PATTERN_CATEGORIES = ("nabhasa", "sankhya")

# Known challenging yogas matching web/src/content/yogas.ts nature classification
CHALLENGING_YOGA_HINTS = (
    "Kemadruma",
    "Daridra",
    "Sakata",
    "Sakat",
    "Graha_Malika",
    "Guru_Chandala",
    "Angaraka",
    "Vish",
    "Kuja",
)


def _clamp1(x: float) -> float:
    return max(-1.0, min(1.0, x))


def _round3(x: float) -> float:
    return round(x, 3) + 0.0


def promise_effect(score: float) -> int:
    if score >= PROMISE_THRESHOLD:
        return 1
    if score <= -PROMISE_THRESHOLD:
        return -1
    return 0


def _strength_value(ratio: float | None) -> float:
    if ratio is None:
        return 0.0
    return max(-1.0, min(1.0, (ratio - 1.1) / 0.4))


def placement_value(planet: str, house: int, vipareeta: bool) -> float:
    if house in TRIKONA:
        return 1.0
    if planet in NATURAL_MALEFICS and house in UPACHAYA_GOOD:
        return 0.5
    if house in KENDRA or house == 11:
        return 0.5
    if house in DUSTHANA:
        return 0.5 if vipareeta else -1.0
    return 0.0


def functional_role(fn: dict[str, Any], planet: str) -> str:
    if planet in (fn.get("benefics") or ()):
        return "benefic"
    if planet in (fn.get("malefics") or ()):
        return "malefic"
    if planet in (fn.get("neutrals") or ()):
        return "neutral"
    return "unclassified"


def _dignity_for(chart: dict[str, Any], planet: str) -> str:
    d = ((chart.get("dignities") or {}).get(planet)) or {}
    if d.get("exalted_sign") or d.get("exaltedSign"):
        return "exalted"
    if d.get("debilitated_sign") or d.get("debilitatedSign"):
        return "debilitated"
    if d.get("moolatrikona_degree_zone") or d.get("moolatrikonaDegreeZone"):
        return "moolatrikona"
    if d.get("own_sign") or d.get("ownSign"):
        return "own"
    if planet in ("Rahu", "Ketu"):
        return "neutral"
    signs = {p: c.SIGNS.index(pos["sign"]) for p, pos in chart["positions"].items()}
    lord = c.LORDS[signs[planet]]
    return str(c.compound_relation(planet, lord, signs))


def _yoga_nature(name: str, category: str) -> str:
    lower = (name or "").lower()
    if any(hint.lower() in lower for hint in CHALLENGING_YOGA_HINTS) or category == "daridra":
        return "challenging"
    return "supportive"


def natal_promise(chart: dict[str, Any]) -> dict[str, dict[str, Any]]:
    """Compute every planet's natal promise matching web/src/engine/promise.ts."""
    positions = chart["positions"]
    signs = {p: c.SIGNS.index(pos["sign"]) for p, pos in positions.items()}
    asc = signs["Asc"]
    sun_lon = float(positions["Sun"]["longitude"])
    moon_lon = float(positions["Moon"]["longitude"])
    waxing = 0.0 < ((moon_lon - sun_lon) % 360.0) < 180.0
    fn = functional_nature(signs, waxing)

    sb = chart.get("shadbala") or {}
    sb_planets = sb.get("planets") or {}
    comb_map = chart.get("combustion") or {}
    yoga_rules = ((chart.get("yogas") or {}).get("rules")) or []
    met = [
        y
        for y in yoga_rules
        if y.get("status") == "conditions_met"
        and y.get("category") not in PATTERN_CATEGORIES
        and len(y.get("participants") or ()) <= 4
    ]

    role_values: dict[str, float] = {}
    out: dict[str, dict[str, Any]] = {}

    for planet in ("Sun", "Moon", "Mars", "Mercury", "Jupiter", "Venus", "Saturn", "Rahu", "Ketu"):
        sign_idx = signs[planet]
        house = c.count(asc, sign_idx)
        if planet in ("Rahu", "Ketu"):
            rules: list[int] = []
            dispositor: str | None = c.LORDS[sign_idx]
        else:
            rules = [h for h in range(1, 13) if c.LORDS[(asc + h - 1) % 12] == planet]
            dispositor = None

        role = functional_role(fn, planet)
        yogakaraka = planet in (fn.get("yogakarakas") or ())
        dignity = _dignity_for(chart, planet)
        owns_trine = any(h in TRIKONA for h in rules)
        vipareeta = (
            (not owns_trine)
            and any(h in DUSTHANA for h in rules)
            and (house in DUSTHANA)
            and dignity != "debilitated"
        )

        if dispositor is not None:
            rv = 0.5 * role_values[dispositor]
        elif yogakaraka:
            rv = 1.0
        else:
            rv = ROLE_VALUE[role]
        if vipareeta:
            rv = max(rv, 0.0)
        role_values[planet] = rv

        ratio: float | None = None
        if planet not in ("Rahu", "Ketu") and planet in sb_planets:
            raw_ratio = sb_planets[planet].get("ratio_to_requirement")
            ratio = float(raw_ratio) if raw_ratio is not None else None

        combust = False
        if planet not in ("Rahu", "Ketu", "Sun"):
            combust = bool((comb_map.get(planet) or {}).get("combust"))

        supportive_yogas: list[str] = []
        challenging_yogas: list[str] = []
        for y in met:
            name = str(y.get("name") or "")
            participants = y.get("participants") or ()
            if planet not in participants or name in VIPAREETA_YOGAS:
                continue
            nature = _yoga_nature(name, str(y.get("category") or ""))
            if nature == "supportive" and not combust:
                supportive_yogas.append(name)
            elif nature == "challenging":
                challenging_yogas.append(name)

        yoga_val = max(-1.0, min(1.0, 0.34 * (len(supportive_yogas) - len(challenging_yogas))))
        score = _round3(
            _clamp1(
                PROMISE_WEIGHTS["role"] * rv
                + PROMISE_WEIGHTS["placement"] * placement_value(planet, house, vipareeta)
                + PROMISE_WEIGHTS["dignity"] * DIGNITY_VALUE.get(dignity, 0.0)
                + PROMISE_WEIGHTS["strength"] * _strength_value(ratio)
                + PROMISE_WEIGHTS["yogas"] * yoga_val
                - (PROMISE_WEIGHTS["combust"] if combust else 0.0)
                - PROMISE_CENTRE
            )
        )

        row: dict[str, Any] = {
            "planet": planet,
            "role": role,
            "yogakaraka": yogakaraka,
            "rules": rules,
            "house": house,
            "dignity": dignity,
            "strength_ratio": ratio,
            "combust": combust,
            "vipareeta": vipareeta,
            "supportive_yogas": supportive_yogas,
            "challenging_yogas": challenging_yogas,
            "score": score,
            "effect": promise_effect(score),
        }
        if dispositor is not None:
            row["dispositor"] = dispositor
        out[planet] = row

    return out


def chain_promise(
    promise: dict[str, dict[str, Any]],
    chain: list[str],
    positions: dict[str, dict[str, Any]],
) -> dict[str, Any]:
    """Combined promise for running [MD, AD, PD] dasha chain (matches promise.ts)."""
    if len(chain) < 2 or not chain[0] or not chain[1]:
        return {"score": 0.0, "effect": 0, "from_main": None}
    md, ad = chain[0], chain[1]
    pd = chain[2] if len(chain) >= 3 and chain[2] else ad
    if md == ad:
        from_main: int | None = None
    else:
        md_sign = c.SIGNS.index(positions[md]["sign"])
        ad_sign = c.SIGNS.index(positions[ad]["sign"])
        from_main = c.count(md_sign, ad_sign)
    relation = 0.0
    if from_main is not None:
        if from_main in (1, 4, 5, 7, 9, 10):
            relation = 0.1
        elif from_main in DUSTHANA:
            relation = -0.1
    score = _round3(
        _clamp1(
            0.3 * promise[md]["score"]
            + 0.5 * promise[ad]["score"]
            + 0.2 * promise[pd]["score"]
            + relation
        )
    )
    return {"score": score, "effect": promise_effect(score), "from_main": from_main}
