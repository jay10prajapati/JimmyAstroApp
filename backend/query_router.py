"""Question Router, Entity Extractor, and Targeted Evidence Packet Builder.

Replaces naive keyword fallback with accurate intent & entity extraction across
planets (including Sanskrit aliases), houses (1-12), signs, nakshatras, vargas,
and met yogas — then pulls ONLY the relevant 7-layer Synthesis Ledger facts
and classical lookup notes BEFORE answering (both non-AI and AI modes).
SPDX-License-Identifier: AGPL-3.0-or-later
"""
from __future__ import annotations

import re
from typing import Any

from vedic_toolkit import core as c

from .birth import sign_name
from .knowledge import get_lord_in_house, get_nakshatra_profile, get_planet_in_house
from .rag import search_classical_texts
from .rules import evaluate_domain

PLANET_ALIASES: dict[str, str] = {
    "sun": "Sun", "surya": "Sun", "ravi": "Sun",
    "moon": "Moon", "chandra": "Moon", "soma": "Moon",
    "mars": "Mars", "mangal": "Mars", "mangala": "Mars", "kuja": "Mars",
    "mercury": "Mercury", "budha": "Mercury",
    "jupiter": "Jupiter", "guru": "Jupiter", "brihaspati": "Jupiter",
    "venus": "Venus", "shukra": "Venus", "sukra": "Venus",
    "saturn": "Saturn", "shani": "Saturn", "sani": "Saturn",
    "rahu": "Rahu", "north node": "Rahu",
    "ketu": "Ketu", "south node": "Ketu",
}

SIGN_ALIASES: dict[str, str] = {
    "aries": "Aries", "mesha": "Aries",
    "taurus": "Taurus", "vrishabha": "Taurus",
    "gemini": "Gemini", "mithuna": "Gemini",
    "cancer": "Cancer", "karka": "Cancer", "karkataka": "Cancer",
    "leo": "Leo", "simha": "Leo",
    "virgo": "Virgo", "kanya": "Virgo",
    "libra": "Libra", "tula": "Libra",
    "scorpio": "Scorpio", "vrishchika": "Scorpio",
    "sagittarius": "Sagittarius", "dhanu": "Sagittarius",
    "capricorn": "Capricorn", "makara": "Capricorn",
    "aquarius": "Aquarius", "kumbha": "Aquarius",
    "pisces": "Pisces", "meena": "Pisces",
}

VARGA_ALIASES: dict[str, str] = {
    "d1": "D1", "rasi": "D1", "rashi": "D1",
    "d2": "D2", "hora": "D2",
    "d9": "D9", "navamsa": "D9", "navamsha": "D9",
    "d10": "D10", "dashamsa": "D10", "dasamsa": "D10", "dashamsha": "D10",
    "d20": "D20", "vimshamsa": "D20",
    "d24": "D24", "chaturvimshamsa": "D24",
    "d27": "D27", "bhamsha": "D27",
}

ORDINAL_WORDS: dict[str, int] = {
    "first": 1, "second": 2, "third": 3, "fourth": 4, "fifth": 5, "sixth": 6,
    "seventh": 7, "eighth": 8, "ninth": 9, "tenth": 10, "eleventh": 11, "twelfth": 12,
}

INTENT_KEYWORDS: dict[str, tuple[str, ...]] = {
    "relationships": ("marry", "married", "marriage", "wedding", "spouse", "wife", "husband", "partner", "relationship", "love", "romance", "divorce"),
    "career": ("career", "job", "work", "boss", "promotion", "profession", "business", "startup", "skill", "office", "vocation", "role", "goal"),
    "wealth_dharma": ("wealth", "money", "finance", "financial", "income", "salary", "debt", "invest", "saving", "rich", "dharma", "spiritual", "purpose", "fortune", "luck"),
    "education": ("education", "study", "exam", "college", "degree", "learn", "learning", "school", "university"),
    "mind": ("mind", "think", "emotion", "pattern", "psychology", "stress", "anxiety", "fear", "lazy", "laziness", "procrastinat", "focus", "habit", "sleep", "overthink", "mood", "struggle", "struggling", "stuck"),
    "timing": ("when", "dasha", "mahadasha", "antardasha", "transit", "gochara", "sade sati", "right now", "today", "this year", "this month", "period", "timing", "current", "future", "next year"),
    "home": ("home", "house life", "property", "mother", "family", "vehicle", "car", "land", "comfort"),
    "foreign": ("foreign", "abroad", "travel", "relocat", "visa", "overseas", "settle"),
}

INTENT_TO_DOMAINS: dict[str, list[str]] = {
    "relationships": ["relationships", "core"],
    "career": ["career", "core"],
    "wealth_dharma": ["wealth_dharma", "core"],
    "education": ["career", "mind"],
    "mind": ["mind", "core"],
    "timing": ["timing", "core"],
    "home": ["mind", "core"],
    "foreign": ["career", "timing"],
}

INTENT_TO_HOUSES: dict[str, list[int]] = {
    "relationships": [7],
    "career": [10, 6, 11],
    "wealth_dharma": [2, 11, 9],
    "education": [4, 5, 9],
    "mind": [1, 4, 5],
    "timing": [1, 10],
    "home": [4],
    "foreign": [12, 9],
}

INTENT_TO_PLANETS: dict[str, list[str]] = {
    "relationships": ["Venus", "Jupiter"],
    "career": ["Saturn", "Sun", "Mercury"],
    "wealth_dharma": ["Jupiter", "Venus"],
    "education": ["Mercury", "Jupiter"],
    "mind": ["Moon", "Mercury"],
    "home": ["Moon", "Venus"],
    "foreign": ["Rahu", "Saturn"],
}


def extract_entities(message: str, ledger: dict[str, Any]) -> dict[str, Any]:
    text = message.lower()

    planets: list[str] = []
    for alias, canonical in PLANET_ALIASES.items():
        if re.search(rf"\b{re.escape(alias)}\b", text) and canonical not in planets:
            planets.append(canonical)

    houses: list[int] = []
    for m in re.finditer(r"\b(1[0-2]|[1-9])(?:st|nd|rd|th)?\s*(?:house|bhava|lord)\b", text):
        h = int(m.group(1))
        if h not in houses:
            houses.append(h)
    for word, h in ORDINAL_WORDS.items():
        if re.search(rf"\b{word}\s+(?:house|bhava|lord)\b", text) and h not in houses:
            houses.append(h)

    signs: list[str] = []
    for alias, canonical in SIGN_ALIASES.items():
        if re.search(rf"\b{re.escape(alias)}\b", text) and canonical not in signs:
            signs.append(canonical)

    vargas: list[str] = []
    for alias, canonical in VARGA_ALIASES.items():
        if re.search(rf"\b{re.escape(alias)}\b", text) and canonical not in vargas:
            vargas.append(canonical)

    nakshatras: list[str] = []
    from .knowledge.nakshatras import NAKSHATRA_PROFILES, _ALIASES
    for name in list(NAKSHATRA_PROFILES.keys()) + list(_ALIASES.keys()):
        if re.search(rf"\b{re.escape(name.lower())}\b", text):
            prof = get_nakshatra_profile(name)
            if prof and prof["name"] not in nakshatras:
                nakshatras.append(prof["name"])

    yogas_met = [
        y["name"]
        for y in (ledger["layers"]["5_yogas_exceptions"].get("met") or [])
        if y.get("name") and y["name"].lower().replace("_", " ").replace("-", " ") in text.replace("_", " ").replace("-", " ")
    ]

    return {
        "planets": planets,
        "houses": sorted(houses),
        "signs": signs,
        "vargas": vargas,
        "nakshatras": nakshatras,
        "yogas": yogas_met,
    }


def detect_intents(message: str, entities: dict[str, Any]) -> list[str]:
    text = message.lower()
    intents: list[str] = []
    # Match timing first so "when will I get married?" captures both timing & relationships
    for intent, keywords in INTENT_KEYWORDS.items():
        if any(kw in text for kw in keywords):
            intents.append(intent)
    if entities["planets"] and "planet_focus" not in intents:
        intents.append("planet_focus")
    if entities["houses"] and "house_focus" not in intents:
        intents.append("house_focus")
    if entities["nakshatras"] and "nakshatra_focus" not in intents:
        intents.append("nakshatra_focus")
    if entities["yogas"] and "yoga_focus" not in intents:
        intents.append("yoga_focus")
    if entities["vargas"] and "varga_focus" not in intents:
        intents.append("varga_focus")
    if not intents:
        intents.append("general_chart")
    return intents


def _planet_detail(planet: str, ledger: dict[str, Any]) -> dict[str, Any]:
    l1 = ledger["layers"]["1_placement_stability"]
    l2 = ledger["layers"]["2_lordship_functional"]
    l3 = ledger["layers"]["3_dignity_strength"]
    l4 = ledger["layers"]["4_interactions"]
    l7 = ledger["layers"]["7_timing_activation"]
    p1 = l1["planets"][planet]
    p2 = l2["planets"][planet]
    p3 = l3["planets"][planet]

    conjunctions = [
        {"with": [x for x in row["planets"] if x != planet][0], "orb_deg": row["orb_deg"]}
        for row in l4["conjunctions"]
        if planet in row["planets"]
    ]
    aspects_given = [row["to"] for row in l4["graha_aspects"] if row["from"] == planet]
    aspects_received = [row["from"] for row in l4["graha_aspects"] if row["to"] == planet]
    house_from_lagna = p1.get("house_from_lagna")

    lord_notes = [
        get_lord_in_house(owned, house_from_lagna, planet)
        for owned in (p2.get("houses_owned") or [])
    ]
    lord_notes = [n for n in lord_notes if n]

    transit_row = (l7.get("transits") or {}).get(planet) or {}
    dasha_active = any(
        ((l7.get(lvl) or {}).get("lord") == planet)
        for lvl in ("mahadasha", "antardasha", "pratyantardasha")
    )

    return {
        "planet": planet,
        "placement": p1,
        "lordship_role": p2,
        "strength": p3,
        "conjunctions": conjunctions,
        "aspects_given": aspects_given,
        "aspects_received": aspects_received,
        "dispositor_chain": (l4.get("dispositor_chains") or {}).get(planet),
        "dasha_active": dasha_active,
        "current_transit": transit_row,
        "classical_planet_in_house": get_planet_in_house(planet, house_from_lagna),
        "classical_lord_in_house": lord_notes,
        "nakshatra_profile": get_nakshatra_profile(p1.get("nakshatra")),
    }


def _house_detail(house: int, ledger: dict[str, Any]) -> dict[str, Any]:
    l1 = ledger["layers"]["1_placement_stability"]
    l3 = ledger["layers"]["3_dignity_strength"]
    asc_idx = l1["lagna"]["sign_index"]
    sign_idx = (asc_idx + house - 1) % 12
    sign = sign_name(sign_idx)
    lord = c.LORDS[sign_idx]
    occupants = [p for p, row in l1["planets"].items() if row.get("house_from_lagna") == house]
    sav_points = (l3.get("sav_by_sign") or {}).get(sign)
    lord_placed = l1["planets"][lord].get("house_from_lagna")
    return {
        "house": house,
        "sign": sign,
        "lord": lord,
        "lord_placed_in_house": lord_placed,
        "occupants": occupants,
        "sav_points": sav_points,
        "classical_lord_note": get_lord_in_house(house, lord_placed, lord),
    }


INTENT_RAG_TERMS: dict[str, str] = {
    "relationships": "D9 Navamsa marriage partnership",
    "career": "D10 Dashamsa career vocation",
    "wealth_dharma": "D2 Hora D20 Vimshamsa dharma wealth",
    "education": "D24 Chaturvimshamsa learning education",
    "mind": "D27 Bhamsha Kemadruma resilience",
    "timing": "Mahadasha Antardasha Gochara double transit",
    "home": "Ardhashtama home 4th",
    "foreign": "12th Dusthana foreign dasha",
}


def _build_rag_query(
    message: str,
    intents: list[str],
    entities: dict[str, Any],
    ledger: dict[str, Any],
) -> str:
    parts: list[str] = [message]
    for intent in intents:
        if intent in INTENT_RAG_TERMS:
            parts.append(INTENT_RAG_TERMS[intent])
    for v in entities.get("vargas") or []:
        parts.append(v)
    for y in entities.get("yogas") or []:
        parts.append(y)
    for p in entities.get("planets") or []:
        parts.append(p)
    lagna_sign = ledger["layers"]["1_placement_stability"]["lagna"].get("sign")
    if lagna_sign and any(i in intents for i in ("planet_focus", "house_focus", "general_chart")):
        parts.append(f"{lagna_sign} Lagna")
    saturn_phase = ledger["layers"]["7_timing_activation"].get("saturn_phase")
    if saturn_phase and saturn_phase != "none" and "timing" in intents:
        parts.append(saturn_phase.replace("_", " "))
    return " ".join(parts)


def build_evidence_packet(message: str, ledger: dict[str, Any]) -> dict[str, Any]:
    """Build a focused, verified Evidence Packet tailored strictly to the user's question."""
    entities = extract_entities(message, ledger)
    intents = detect_intents(message, entities)

    # Determine relevant domains
    domains: list[str] = []
    for intent in intents:
        for dom in INTENT_TO_DOMAINS.get(intent, []):
            if dom not in domains:
                domains.append(dom)
    if not domains:
        if any(i in intents for i in ("planet_focus", "house_focus", "yoga_focus", "nakshatra_focus")):
            domains = ["core"]
        else:
            domains = ["core", "timing"]

    # Determine relevant houses (explicit first, then intent-implied)
    target_houses: list[int] = list(entities["houses"])
    for intent in intents:
        for h in INTENT_TO_HOUSES.get(intent, []):
            if h not in target_houses:
                target_houses.append(h)

    house_details = [_house_detail(h, ledger) for h in target_houses[:4]]

    # Determine relevant planets (explicit + house lords + intent-implied)
    target_planets: list[str] = list(entities["planets"])
    for hd in house_details:
        if hd["lord"] not in target_planets:
            target_planets.append(hd["lord"])
        for occ in hd["occupants"]:
            if occ not in target_planets:
                target_planets.append(occ)
    for intent in intents:
        for p in INTENT_TO_PLANETS.get(intent, []):
            if p not in target_planets:
                target_planets.append(p)
    if not target_planets:
        target_planets = ["Moon", "Sun"]

    planet_details = [_planet_detail(p, ledger) for p in target_planets[:5]]

    # Collect matching rules across selected domains
    findings: list[dict[str, Any]] = []
    for dom in domains[:3]:
        findings.extend(evaluate_domain(dom, ledger))

    # Sensitivity & cusp notes scoped to focused planets/vargas
    l1 = ledger["layers"]["1_placement_stability"]
    l7 = ledger["layers"]["7_timing_activation"]
    unstable = l1.get("unstable_varga_placements") or {}
    sensitivity_warnings: list[str] = []
    if unstable:
        sensitivity_warnings.append(
            "Within ±5 min of birth time, placements shift in: " + ", ".join(sorted(unstable.keys())) + "."
        )
    for cw in (l1.get("bhava_chalit_cusp_warnings") or []):
        if cw["planet"] in target_planets:
            sensitivity_warnings.append(f"{cw['planet']} is at {cw['degree_in_sign']}° {cw['sign']} (near sign cusp).")

    # Enriched BM25 lookup over curated classical Parashari packs (+ local/ notes)
    rag_query = _build_rag_query(message, intents, entities, ledger)
    rag_hits = search_classical_texts(rag_query, max_hits=4)

    # Primary kind label for legacy callers
    primary_kind = next((i for i in ("relationships", "career", "wealth_dharma", "mind", "timing") if i in intents), intents[0])

    return {
        "question": message,
        "kind": primary_kind,
        "intents": intents,
        "entities": entities,
        "domains": domains,
        "lagna": l1["lagna"],
        "focused_planets": planet_details,
        "focused_houses": house_details,
        "findings": findings,
        "confirmation": {dom: ledger["layers"]["6_confirmation"].get(dom) for dom in domains if dom in ledger["layers"]["6_confirmation"]},
        "timing": {
            "mahadasha": l7.get("mahadasha"),
            "antardasha": l7.get("antardasha"),
            "pratyantardasha": l7.get("pratyantardasha"),
            "chain_promise": l7.get("chain_promise"),
            "saturn_phase": l7.get("saturn_phase"),
        },
        "sensitivity_warnings": sensitivity_warnings,
        "rag_hits": rag_hits,
    }
