"""Shared chart-tool contract used by in-app chat and MCP server.

Every personal question goes through these tools. They return computed
evidence only; they do not invent placements or event predictions.
SPDX-License-Identifier: AGPL-3.0-or-later
"""
from __future__ import annotations

from datetime import datetime, timedelta, timezone
from typing import Any, Callable

from vedic_toolkit import analysis, core as c, dashas
from vedic_toolkit.astronomy import dated

from .birth import sign_name, to_engine_spec, year_model_name
from .glossary import get_glossary as lookup_glossary
from .knowledge import get_lord_in_house, get_nakshatra_profile, get_planet_in_house
from .mapper import career_pack, psychology_pack
from .matching import ashta_koota
from .promise import natal_promise as compute_natal_promise
from .query_router import _house_detail, _planet_detail
from .rag import search_classical_texts
from .rules import evaluate_all_domains, evaluate_domain
from .synthesis import build_synthesis_ledger

_CACHE: dict[str, dict[str, Any]] = {}
ALL_PLANETS = ("Sun", "Moon", "Mars", "Mercury", "Jupiter", "Venus", "Saturn", "Rahu", "Ketu")
ALL_VARGAS = tuple(f"D{n}" for n in c.VARGAS)


def _cache_key(spec: dict[str, Any]) -> str:
    import json
    return json.dumps(spec, sort_keys=True)


def compute_chart(birth: dict[str, Any], settings: dict[str, Any] | None = None) -> dict[str, Any]:
    spec, warnings = to_engine_spec(birth, settings)
    key = _cache_key(spec)
    cached = _CACHE.get(key)
    if cached is None:
        cached = analysis.chart(spec)
        _CACHE[key] = cached
        if len(_CACHE) > 16:
            _CACHE.pop(next(iter(_CACHE)))
    chart = dict(cached)
    chart["warnings"] = list(chart.get("warnings") or []) + warnings
    return chart


def _planet_row(chart: dict[str, Any], planet: str) -> dict[str, Any]:
    pos = chart["positions"][planet]
    houses = chart.get("houses_from_references", {}).get("Asc", {})
    nak = pos.get("nakshatra") or {}
    return {
        "planet": planet,
        "sign": sign_name(pos.get("sign")),
        "degree": pos.get("degree") or pos.get("longitude"),
        "house": houses.get(planet),
        "nakshatra": nak.get("name") if isinstance(nak, dict) else nak,
        "pada": nak.get("pada") if isinstance(nak, dict) else None,
        "retrograde": bool(pos.get("retrograde") or (pos.get("speed_deg_day") or 0) < 0),
        "dignity": (chart.get("dignities") or {}).get(planet),
    }


def _find_running(periods: list[dict[str, Any]], when: datetime) -> dict[str, Any] | None:
    stamp = when.isoformat()
    for period in periods:
        start, end = period.get("start"), period.get("end")
        if start and end and start <= stamp < end:
            return period
    return None


def _parse_varga_num(varga: str | int | None) -> int:
    if varga is None:
        return 1
    if isinstance(varga, int):
        return varga if varga in c.VARGAS else 1
    raw = str(varga).strip().upper().lstrip("D")
    try:
        num = int(raw)
    except ValueError:
        raise ValueError(f"Unsupported varga '{varga}'. Supported: {', '.join(ALL_VARGAS)}")
    if num not in c.VARGAS:
        raise ValueError(f"Unsupported varga '{varga}'. Supported: {', '.join(ALL_VARGAS)}")
    return num


# ---------------------------------------------------------------------------
# Existing core tools
# ---------------------------------------------------------------------------

def get_profile_chart(birth: dict[str, Any], settings: dict[str, Any] | None = None) -> dict[str, Any]:
    chart = compute_chart(birth, settings)
    planets = [_planet_row(chart, p) for p in ALL_PLANETS]
    lagna = chart["positions"]["Asc"]
    vargas = {}
    for key in ("D1", "D9", "D10", "D24", "D27"):
        block = (chart.get("divisional_charts") or {}).get(key) or {}
        vargas[key] = {
            "ascendant": sign_name((block.get("signs") or {}).get("Asc")),
            "houses_from_asc": block.get("houses_from_asc"),
        }
    return {
        "tool": "get_profile_chart",
        "lagna": {"sign": sign_name(lagna.get("sign")), "degree": lagna.get("degree") or lagna.get("longitude")},
        "planets": planets,
        "panchanga": chart.get("panchanga"),
        "chara_karakas": chart.get("chara_karakas"),
        "vargas": vargas,
        "warnings": chart.get("warnings") or [],
        "calculation_settings": chart.get("calculation_settings"),
        "interpretation_status": "calculated evidence; no event probabilities inferred",
    }


def get_strengths(birth: dict[str, Any], settings: dict[str, Any] | None = None) -> dict[str, Any]:
    chart = compute_chart(birth, settings)
    shadbala = chart.get("shadbala") or {}
    planets = shadbala.get("planets") or {}
    rows = []
    for planet, row in planets.items():
        rows.append({
            "planet": planet,
            "ratio_to_requirement": row.get("ratio_to_requirement"),
            "total": row.get("total") or row.get("total_virupa") or row.get("rupas"),
            "strong": (row.get("ratio_to_requirement") or 0) >= 1,
        })
    rows.sort(key=lambda r: r.get("ratio_to_requirement") or 0, reverse=True)
    review = chart.get("yoga_review") or {}
    return {
        "tool": "get_strengths",
        "shadbala": rows,
        "vimsopaka": chart.get("vimsopaka"),
        "dignities": chart.get("dignities"),
        "combustion": chart.get("combustion"),
        "functional_nature": review.get("functional_nature"),
        "warnings": chart.get("warnings") or [],
    }


def get_yogas(birth: dict[str, Any], settings: dict[str, Any] | None = None) -> dict[str, Any]:
    chart = compute_chart(birth, settings)
    rules = ((chart.get("yogas") or {}).get("rules")) or []
    met = [
        {
            "name": row.get("name"),
            "status": row.get("status"),
            "participants": row.get("participants"),
            "category": row.get("category"),
        }
        for row in rules
        if row.get("status") == "conditions_met"
    ]
    return {
        "tool": "get_yogas",
        "met_count": len(met),
        "met": met[:24],
        "review": (chart.get("yoga_review") or {}).get("catalog_review"),
        "note": "A yoga hit is a structural match, not a promised outcome.",
    }


def get_natal_promise(birth: dict[str, Any], settings: dict[str, Any] | None = None) -> dict[str, Any]:
    chart = compute_chart(birth, settings)
    promise_map = compute_natal_promise(chart)
    strengths = get_strengths(birth, settings)
    profile = get_profile_chart(birth, settings)
    by_planet = {row["planet"]: row for row in profile["planets"]}
    promise = []
    for planet, pr in promise_map.items():
        place = by_planet.get(planet) or {}
        promise.append({
            "planet": planet,
            "house": place.get("house"),
            "sign": place.get("sign"),
            "role": pr["role"],
            "yogakaraka": pr["yogakaraka"],
            "dignity": pr["dignity"],
            "combust": pr["combust"],
            "vipareeta": pr["vipareeta"],
            "strong": (pr["strength_ratio"] or 0) >= 1 if pr["strength_ratio"] is not None else None,
            "ratio_to_requirement": pr["strength_ratio"],
            "promise_score": pr["score"],
            "promise_effect": pr["effect"],
            "met_yogas": pr["supportive_yogas"] + pr["challenging_yogas"],
            "supportive_yogas": pr["supportive_yogas"],
            "challenging_yogas": pr["challenging_yogas"],
        })
    return {
        "tool": "get_natal_promise",
        "planets": promise,
        "functional_nature": strengths.get("functional_nature"),
        "model": "unified promise.ts parity port",
    }


def get_current_period(birth: dict[str, Any], settings: dict[str, Any] | None = None, at: str | None = None) -> dict[str, Any]:
    spec, warnings = to_engine_spec(birth, settings)
    dt, jd, lat, lon, eph = analysis.load_birth(spec)
    moon = eph.positions(jd, lat, lon)["Moon"]["longitude"]
    model = year_model_name(settings)
    periods = dated(dashas.vimsottari(moon, depth=2), jd, eph, model, dt.tzinfo)
    when = datetime.fromisoformat(at) if at else datetime.now(dt.tzinfo or timezone.utc)
    if when.tzinfo is None:
        when = when.replace(tzinfo=dt.tzinfo or timezone.utc)
    maha = _find_running(periods, when)
    antara = _find_running(maha.get("children") or [], when) if maha else None
    prat = _find_running(antara.get("children") or [], when) if antara else None
    transit = analysis.transits(spec, when.isoformat(), 1)
    return {
        "tool": "get_current_period",
        "at": when.isoformat(),
        "year_model": model,
        "mahadasha": None if not maha else {"lord": maha["lord"], "start": maha["start"], "end": maha["end"]},
        "antardasha": None if not antara else {"lord": antara["lord"], "start": antara["start"], "end": antara["end"]},
        "pratyantardasha": None if not prat else {"lord": prat["lord"], "start": prat["start"], "end": prat["end"]},
        "transits": {
            planet: {
                "sign": sign_name((row.get("transit_position") or {}).get("sign")),
                "house_from_lagna": row.get("house_from_natal_varga_asc"),
                "house_from_moon": row.get("house_from_natal_varga_moon"),
                "SAV_points": row.get("SAV_points"),
            }
            for planet, row in (transit.get("planets") or {}).items()
        },
        "warnings": warnings,
    }


def get_timing_context(birth: dict[str, Any], settings: dict[str, Any] | None = None) -> dict[str, Any]:
    period = get_current_period(birth, settings)
    chart = compute_chart(birth, settings)
    moon = _planet_row(chart, "Moon")
    return {
        "tool": "get_timing_context",
        "moon_now_from_natal": period["transits"].get("Moon"),
        "natal_moon": moon,
        "current_period": {
            "mahadasha": period["mahadasha"],
            "antardasha": period["antardasha"],
        },
        "note": "Day ratings and muhurta timings remain on the Today screen; this tool supplies the chart timing context for chat.",
    }


def get_psychology_pack_tool(birth: dict[str, Any], settings: dict[str, Any] | None = None) -> dict[str, Any]:
    chart = compute_chart(birth, settings)
    period = get_current_period(birth, settings)
    ledger = get_synthesis_ledger(birth, settings)
    pack = psychology_pack(chart, period)
    pack["tool"] = "get_psychology_pack"
    pack["findings"] = evaluate_domain("mind", ledger)
    pack["confirmation"] = ledger["layers"]["6_confirmation"]["mind"]
    return pack


def get_career_pack_tool(birth: dict[str, Any], settings: dict[str, Any] | None = None) -> dict[str, Any]:
    chart = compute_chart(birth, settings)
    period = get_current_period(birth, settings)
    ledger = get_synthesis_ledger(birth, settings)
    pack = career_pack(chart, period)
    pack["tool"] = "get_career_pack"
    pack["findings"] = evaluate_domain("career", ledger)
    pack["confirmation"] = ledger["layers"]["6_confirmation"]["career"]
    return pack


def check_birth_time_sensitivity(birth: dict[str, Any], settings: dict[str, Any] | None = None, minutes: float = 5) -> dict[str, Any]:
    spec, warnings = to_engine_spec(birth, settings)
    result = analysis.sensitivity(spec, minutes=minutes, step_seconds=30)
    return {
        "tool": "check_birth_time_sensitivity",
        "range_minutes": result.get("range_minutes"),
        "unstable_varga_placements": result.get("unstable_varga_placements"),
        "limitation": result.get("limitation"),
        "warnings": warnings,
    }


def get_synthesis_ledger(birth: dict[str, Any], settings: dict[str, Any] | None = None) -> dict[str, Any]:
    chart = compute_chart(birth, settings)
    period = get_current_period(birth, settings)
    sens = check_birth_time_sensitivity(birth, settings, minutes=5)
    ledger = build_synthesis_ledger(chart, period=period, sensitivity=sens)
    ledger["tool"] = "get_synthesis_ledger"
    return ledger


def get_dual_mode_report(birth: dict[str, Any], settings: dict[str, Any] | None = None) -> dict[str, Any]:
    ledger = get_synthesis_ledger(birth, settings)
    domains = evaluate_all_domains(ledger)
    l1 = ledger["layers"]["1_placement_stability"]
    l2 = ledger["layers"]["2_lordship_functional"]
    l5 = ledger["layers"]["5_yogas_exceptions"]
    l6 = ledger["layers"]["6_confirmation"]
    l7 = ledger["layers"]["7_timing_activation"]
    return {
        "tool": "get_dual_mode_report",
        "lagna": l1["lagna"],
        "moon": l1["planets"]["Moon"],
        "sun": l1["planets"]["Sun"],
        "functional_nature": l2["functional_nature"],
        "badhaka_sign": l2["badhaka_sign"],
        "badhaka_lord": l2["badhaka_lord"],
        "bhava_chalit_cusp_warnings": l1["bhava_chalit_cusp_warnings"],
        "unstable_varga_placements": l1["unstable_varga_placements"],
        "pending_mercury_nature": (l5.get("yoga_review") or {}).get("pending_mercury_nature", False),
        "timing": {
            "mahadasha": l7.get("mahadasha"),
            "antardasha": l7.get("antardasha"),
            "pratyantardasha": l7.get("pratyantardasha"),
            "chain_promise": l7.get("chain_promise"),
            "saturn_phase": l7.get("saturn_phase"),
        },
        "confirmation": l6,
        "domains": domains,
        "ledger": ledger,
        "calculation_settings": ledger.get("calculation_settings"),
        "warnings": ledger.get("warnings") or [],
        "disclaimer": "Traditional Parashari indications are for self-reflection and learning — not guaranteed predictions or medical, legal, financial, or psychiatric advice.",
    }


def get_glossary_tool(birth: dict[str, Any] | None = None, settings: dict[str, Any] | None = None, term: str | None = None) -> dict[str, Any]:
    data = lookup_glossary(term)
    data["tool"] = "get_glossary"
    return data


# ---------------------------------------------------------------------------
# 10 new fine-grained predictive & entity MCP tools
# ---------------------------------------------------------------------------

def get_planet_analysis(birth: dict[str, Any], settings: dict[str, Any] | None = None, planet: str = "Moon") -> dict[str, Any]:
    canonical = next((p for p in ALL_PLANETS if p.lower() == str(planet).strip().lower()), None)
    if not canonical:
        raise ValueError(f"Unknown planet '{planet}'. Expected one of: {', '.join(ALL_PLANETS)}")
    ledger = get_synthesis_ledger(birth, settings)
    detail = _planet_detail(canonical, ledger)
    detail["tool"] = "get_planet_analysis"
    return detail


def get_house_analysis(birth: dict[str, Any], settings: dict[str, Any] | None = None, house: int = 1) -> dict[str, Any]:
    h = int(house)
    if not 1 <= h <= 12:
        raise ValueError("house must be between 1 and 12")
    ledger = get_synthesis_ledger(birth, settings)
    detail = _house_detail(h, ledger)
    detail["lord_analysis"] = _planet_detail(detail["lord"], ledger)
    detail["tool"] = "get_house_analysis"
    return detail


def get_varga_chart(birth: dict[str, Any], settings: dict[str, Any] | None = None, varga: str = "D9") -> dict[str, Any]:
    num = _parse_varga_num(varga)
    key = f"D{num}"
    chart = compute_chart(birth, settings)
    block = (chart.get("divisional_charts") or {}).get(key) or {}
    return {
        "tool": "get_varga_chart",
        "varga": key,
        "ascendant": sign_name((block.get("signs") or {}).get("Asc")),
        "signs": {p: sign_name(s) for p, s in (block.get("signs") or {}).items()},
        "houses_from_asc": block.get("houses_from_asc"),
        "arudhas": block.get("arudhas"),
    }


def get_dasha_timeline(
    birth: dict[str, Any],
    settings: dict[str, Any] | None = None,
    years_ahead: int = 5,
    from_date: str | None = None,
) -> dict[str, Any]:
    years = max(1, min(30, int(years_ahead or 5)))
    spec, warnings = to_engine_spec(birth, settings)
    dt, jd, lat, lon, eph = analysis.load_birth(spec)
    moon = eph.positions(jd, lat, lon)["Moon"]["longitude"]
    model = year_model_name(settings)
    periods = dated(dashas.vimsottari(moon, depth=1), jd, eph, model, dt.tzinfo)
    start_dt = datetime.fromisoformat(from_date) if from_date else datetime.now(dt.tzinfo or timezone.utc)
    if start_dt.tzinfo is None:
        start_dt = start_dt.replace(tzinfo=dt.tzinfo or timezone.utc)
    end_dt = start_dt + timedelta(days=int(years * 365.25))
    start_iso, end_iso = start_dt.isoformat(), end_dt.isoformat()

    upcoming: list[dict[str, Any]] = []
    for maha in periods:
        if maha["end"] <= start_iso or maha["start"] >= end_iso:
            continue
        for antara in maha.get("children") or []:
            if antara["end"] <= start_iso or antara["start"] >= end_iso:
                continue
            upcoming.append({
                "mahadasha": maha["lord"],
                "antardasha": antara["lord"],
                "start": antara["start"][:10],
                "end": antara["end"][:10],
            })
    return {
        "tool": "get_dasha_timeline",
        "from_date": start_iso[:10],
        "to_date": end_iso[:10],
        "year_model": model,
        "periods": upcoming[:40],
        "warnings": warnings,
    }


def get_transits_at(
    birth: dict[str, Any],
    settings: dict[str, Any] | None = None,
    date: str | None = None,
    varga: str | int = 1,
) -> dict[str, Any]:
    spec, warnings = to_engine_spec(birth, settings)
    dt, _, _, _, _ = analysis.load_birth(spec)
    num = _parse_varga_num(varga)
    when = datetime.fromisoformat(date) if date else datetime.now(dt.tzinfo or timezone.utc)
    if when.tzinfo is None:
        when = when.replace(tzinfo=dt.tzinfo or timezone.utc)
    transit = analysis.transits(spec, when.isoformat(), num)
    return {
        "tool": "get_transits_at",
        "at": transit["at"],
        "natal_reference": transit["natal_reference"],
        "planets": {
            planet: {
                "sign": sign_name((row.get("transit_position") or {}).get("sign")),
                "house_from_lagna": row.get("house_from_natal_varga_asc"),
                "house_from_moon": row.get("house_from_natal_varga_moon"),
                "aspected_natal_planets": row.get("aspected_natal_planets"),
                "SAV_points": row.get("SAV_points"),
                "ashtakavarga": row.get("ashtakavarga"),
            }
            for planet, row in (transit.get("planets") or {}).items()
        },
        "warnings": warnings,
    }


def get_varshaphal(
    birth: dict[str, Any],
    settings: dict[str, Any] | None = None,
    completed_years: int | None = None,
    year: int | None = None,
) -> dict[str, Any]:
    spec, warnings = to_engine_spec(birth, settings)
    dt, _, _, _, _ = analysis.load_birth(spec)
    if completed_years is None:
        target_year = int(year) if year is not None else datetime.now(dt.tzinfo or timezone.utc).year
        completed_years = max(0, target_year - dt.year)
    result = analysis.solar_return(spec, int(completed_years))
    return {
        "tool": "get_varshaphal",
        "completed_years": completed_years,
        "return_details": result.get("return_details"),
        "local_datetime": result.get("local_datetime"),
        "lagna": sign_name((result.get("positions") or {}).get("Asc", {}).get("sign")),
        "planets": {
            p: {
                "sign": sign_name(row.get("sign")),
                "house": ((result.get("houses_from_references") or {}).get("Asc") or {}).get(p),
            }
            for p, row in (result.get("positions") or {}).items()
            if p != "Asc"
        },
        "harsha_bala": result.get("harsha_bala"),
        "year_lord_candidates": result.get("year_lord_candidates"),
        "warnings": warnings,
    }


def get_ashtakavarga(birth: dict[str, Any], settings: dict[str, Any] | None = None, varga: str | int = 1) -> dict[str, Any]:
    num = _parse_varga_num(varga)
    chart = compute_chart(birth, settings)
    av = chart.get("ashtakavarga") or {}
    asc_idx = c.SIGNS.index(chart["positions"]["Asc"]["sign"])
    sav = av.get("SAV") or []
    return {
        "tool": "get_ashtakavarga",
        "varga": f"D{num}",
        "sav_by_sign": {sign_name(i): sav[i] for i in range(12)} if len(sav) == 12 else {},
        "sav_by_house": {str(h): sav[(asc_idx + h - 1) % 12] for h in range(1, 13)} if len(sav) == 12 else {},
        "bav": {p: vals for p, vals in (av.get("BAV") or {}).items()},
        "note": "SAV ~28 is average; 30+ shows strong collective support, under 25 asks for extra effort.",
    }


def get_yoga_details(
    birth: dict[str, Any],
    settings: dict[str, Any] | None = None,
    name: str | None = None,
    category: str | None = None,
) -> dict[str, Any]:
    chart = compute_chart(birth, settings)
    rules = ((chart.get("yogas") or {}).get("rules")) or []
    hits = [r for r in rules if r.get("status") == "conditions_met"]
    if name:
        needle = name.strip().lower()
        hits = [r for r in hits if needle in str(r.get("name") or "").lower()]
    if category:
        cat = category.strip().lower()
        hits = [r for r in hits if str(r.get("category") or "").lower() == cat]
    review = chart.get("yoga_review") or {}
    return {
        "tool": "get_yoga_details",
        "count": len(hits),
        "yogas": hits[:20],
        "review_status": review.get("status"),
        "interactions": review.get("interactions") or [],
        "raaja_magnitude": (review.get("raaja_magnitude") or [])[:10],
    }


def lookup_classical_text(
    birth: dict[str, Any] | None = None,
    settings: dict[str, Any] | None = None,
    query: str = "",
) -> dict[str, Any]:
    hits = search_classical_texts(query, max_hits=5)
    return {
        "tool": "lookup_classical_text",
        "query": query,
        "local_text_hits": hits,
        "note": "Add Markdown/text excerpts under docs/classical_texts/ to expand local citation search.",
    }


def match_profiles(
    birth: dict[str, Any],
    settings: dict[str, Any] | None = None,
    birth_b: dict[str, Any] | None = None,
) -> dict[str, Any]:
    if not birth_b:
        raise ValueError("match_profiles requires birth_b (second person's birth details).")
    chart_a = compute_chart(birth, settings)
    chart_b = compute_chart(birth_b, settings)
    moon_a = float(chart_a["positions"]["Moon"]["longitude"])
    moon_b = float(chart_b["positions"]["Moon"]["longitude"])
    result = ashta_koota(moon_a, moon_b)
    result["tool"] = "match_profiles"
    result["person_a_moon"] = {"sign": sign_name(chart_a["positions"]["Moon"]["sign"]), "nakshatra": chart_a["positions"]["Moon"]["nakshatra"]["name"]}
    result["person_b_moon"] = {"sign": sign_name(chart_b["positions"]["Moon"]["sign"]), "nakshatra": chart_b["positions"]["Moon"]["nakshatra"]["name"]}
    return result


# ---------------------------------------------------------------------------
# Unified Registry & Typed JSON Schemas
# ---------------------------------------------------------------------------

TOOLS: dict[str, Callable[..., dict[str, Any]]] = {
    "get_profile_chart": get_profile_chart,
    "get_strengths": get_strengths,
    "get_yogas": get_yogas,
    "get_natal_promise": get_natal_promise,
    "get_current_period": get_current_period,
    "get_timing_context": get_timing_context,
    "get_psychology_pack": get_psychology_pack_tool,
    "get_career_pack": get_career_pack_tool,
    "check_birth_time_sensitivity": check_birth_time_sensitivity,
    "get_synthesis_ledger": get_synthesis_ledger,
    "get_dual_mode_report": get_dual_mode_report,
    "get_glossary": get_glossary_tool,
    "get_planet_analysis": get_planet_analysis,
    "get_house_analysis": get_house_analysis,
    "get_varga_chart": get_varga_chart,
    "get_dasha_timeline": get_dasha_timeline,
    "get_transits_at": get_transits_at,
    "get_varshaphal": get_varshaphal,
    "get_ashtakavarga": get_ashtakavarga,
    "get_yoga_details": get_yoga_details,
    "lookup_classical_text": lookup_classical_text,
    "match_profiles": match_profiles,
}

_BIRTH_PROP = {"type": "object", "description": "Birth date, time, timezone, latitude, longitude"}
_SETTINGS_PROP = {"type": "object", "description": "Optional ayanamsa, node, yearModel"}

_EXTRA_PARAMS: dict[str, tuple[dict[str, Any], list[str], str]] = {
    "get_planet_analysis": (
        {"planet": {"type": "string", "enum": list(ALL_PLANETS), "description": "Planet to inspect in 7-layer detail"}},
        ["planet"],
        "Deep 7-layer analysis of one planet (placement, dignity, Shadbala, avasthas, aspects, conjunctions, lordship, classical 108/144/nakshatra notes).",
    ),
    "get_house_analysis": (
        {"house": {"type": "integer", "minimum": 1, "maximum": 12, "description": "Whole-sign house number (1-12)"}},
        ["house"],
        "Deep analysis of one house: occupants, SAV bindus, lord full profile, and BPHS ch. 24 lord-in-house note.",
    ),
    "get_varga_chart": (
        {"varga": {"type": "string", "enum": list(ALL_VARGAS), "description": "Divisional chart code (e.g., D9, D10, D24, D2, D20, D27)"}},
        ["varga"],
        "Compute any of the 20 divisional charts (D1-D60) with ascendant, signs, houses, and arudhas.",
    ),
    "get_dasha_timeline": (
        {
            "years_ahead": {"type": "integer", "minimum": 1, "maximum": 30, "description": "Number of years ahead to list (default 5)"},
            "from_date": {"type": "string", "description": "Optional ISO start date (defaults to today)"},
        },
        [],
        "Upcoming Vimshottari Mahadasha and Antardasha periods for timing questions.",
    ),
    "get_transits_at": (
        {
            "date": {"type": "string", "description": "ISO date/datetime for transit calculation (e.g., 2027-06-01)"},
            "varga": {"type": "string", "description": "Natal varga reference (default D1)"},
        },
        ["date"],
        "Gochara transits at any past or future date against natal D1 or varga chart with Ashtakavarga support.",
    ),
    "get_varshaphal": (
        {
            "completed_years": {"type": "integer", "minimum": 0, "description": "Completed age years for solar return"},
            "year": {"type": "integer", "description": "Optional calendar year (defaults to current year)"},
        },
        [],
        "Tajaka annual solar return (Varshaphal) chart with return lagna, Harsha bala, and year-lord candidates.",
    ),
    "get_ashtakavarga": (
        {"varga": {"type": "string", "description": "Optional varga code (default D1)"}},
        [],
        "Full Bhinna (BAV) and Sarva (SAV) Ashtakavarga strength table by sign and house.",
    ),
    "get_yoga_details": (
        {
            "name": {"type": "string", "description": "Optional yoga name filter (e.g., Gaja-Kesari, Harsha)"},
            "category": {"type": "string", "description": "Optional category filter (e.g., raja, dhana, daridra)"},
        },
        [],
        "Detailed yoga condition matches with yoga_review weakening factors, cancellations, and pending ties.",
    ),
    "lookup_classical_text": (
        {"query": {"type": "string", "description": "Topic, Lagna, dasha, yoga, transit, or varga phrase to search in classical Parashari reference notes"}},
        ["query"],
        "BM25 search across curated Classical Parashari reference packs (BPHS dasha effects, Phaladeepika Gochara/Sade Sati, Laghu Parashari all 12 Lagnas, yoga cancellations/exceptions, D2-D27 varga guides) plus any personal notes in docs/classical_texts/local/.",
    ),
    "match_profiles": (
        {"birth_b": {"type": "object", "description": "Second person's birth details (date, time, timezone, latitude, longitude)"}},
        ["birth_b"],
        "Compute Ashta Koota (36-point) Kundli matching between two birth profiles.",
    ),
    "get_current_period": (
        {"at": {"type": "string", "description": "Optional ISO datetime (defaults to now)"}},
        [],
        "Current Vimshottari MD/AD/PD dasha chain and planetary transits.",
    ),
    "check_birth_time_sensitivity": (
        {"minutes": {"type": "number", "description": "Plus/minus range in minutes (default 5)"}},
        [],
        "Check which divisional charts shift within ±minutes of birth time.",
    ),
    "get_glossary": (
        {"term": {"type": "string", "description": "Optional Sanskrit term to look up"}},
        [],
        "Plain-English definitions for transliterated Sanskrit Jyotish terms.",
    ),
}

_NO_BIRTH_TOOLS = {"get_glossary", "lookup_classical_text"}


def _build_schema(name: str, include_birth: bool) -> dict[str, Any]:
    extra_props, extra_req, custom_desc = _EXTRA_PARAMS.get(
        name, ({}, [], f"JimmyAstroApp chart tool: {name.replace('_', ' ')}.")
    )
    props: dict[str, Any] = {}
    req: list[str] = []
    if include_birth and name not in _NO_BIRTH_TOOLS:
        props["birth"] = _BIRTH_PROP
        props["settings"] = _SETTINGS_PROP
        req.append("birth")
    props.update(extra_props)
    req.extend(extra_req)
    return {
        "name": name,
        "description": custom_desc,
        "inputSchema": {
            "type": "object",
            "properties": props,
            "required": req,
        },
    }


TOOL_SCHEMAS = [_build_schema(name, include_birth=True) for name in TOOLS]


def chat_tool_schemas() -> list[dict[str, Any]]:
    """Tool schemas for in-app Chat: omits birth/settings because backend auto-injects them."""
    return [_build_schema(name, include_birth=False) for name in TOOLS if name != "match_profiles"]


def call_tool(tool_name: str, birth: dict[str, Any] | None, settings: dict[str, Any] | None = None, **kwargs: Any) -> dict[str, Any]:
    if tool_name not in TOOLS:
        raise ValueError(f"Unknown tool: {tool_name}")
    fn = TOOLS[tool_name]
    if tool_name == "get_glossary":
        return fn(term=kwargs.get("term"))
    if tool_name == "lookup_classical_text":
        return fn(query=str(kwargs.get("query") or ""))
    if not birth:
        raise ValueError(f"Tool '{tool_name}' requires birth details.")
    if tool_name == "get_current_period":
        return fn(birth, settings, at=kwargs.get("at"))
    if tool_name == "check_birth_time_sensitivity":
        return fn(birth, settings, minutes=float(kwargs.get("minutes") or 5))
    if tool_name == "get_planet_analysis":
        return fn(birth, settings, planet=str(kwargs.get("planet") or "Moon"))
    if tool_name == "get_house_analysis":
        return fn(birth, settings, house=int(kwargs.get("house") or 1))
    if tool_name == "get_varga_chart":
        return fn(birth, settings, varga=str(kwargs.get("varga") or "D9"))
    if tool_name == "get_dasha_timeline":
        return fn(birth, settings, years_ahead=int(kwargs.get("years_ahead") or 5), from_date=kwargs.get("from_date"))
    if tool_name == "get_transits_at":
        return fn(birth, settings, date=kwargs.get("date"), varga=kwargs.get("varga") or 1)
    if tool_name == "get_varshaphal":
        return fn(birth, settings, completed_years=kwargs.get("completed_years"), year=kwargs.get("year"))
    if tool_name == "get_ashtakavarga":
        return fn(birth, settings, varga=kwargs.get("varga") or 1)
    if tool_name == "get_yoga_details":
        return fn(birth, settings, name=kwargs.get("name"), category=kwargs.get("category"))
    if tool_name == "match_profiles":
        return fn(birth, settings, birth_b=kwargs.get("birth_b"))
    return fn(birth, settings)
