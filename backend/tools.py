"""Shared chart-tool contract used by in-app chat now and MCP later.

Every personal question must go through these tools. They return computed
evidence only; they do not invent placements or event predictions.
SPDX-License-Identifier: AGPL-3.0-or-later
"""
from __future__ import annotations

from datetime import datetime, timezone
from typing import Any, Callable

from vedic_toolkit import analysis, dashas
from vedic_toolkit.astronomy import dated

from .birth import sign_name, to_engine_spec, year_model_name
from .mapper import career_pack, psychology_pack

_CACHE: dict[str, dict[str, Any]] = {}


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


def get_profile_chart(birth: dict[str, Any], settings: dict[str, Any] | None = None) -> dict[str, Any]:
    chart = compute_chart(birth, settings)
    planets = [_planet_row(chart, p) for p in ("Sun", "Moon", "Mars", "Mercury", "Jupiter", "Venus", "Saturn", "Rahu", "Ketu")]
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
    strengths = get_strengths(birth, settings)
    yogas = get_yogas(birth, settings)
    chart = get_profile_chart(birth, settings)
    by_planet = {row["planet"]: row for row in chart["planets"]}
    promise = []
    for row in strengths["shadbala"]:
        planet = row["planet"]
        place = by_planet.get(planet) or {}
        supportive = [y["name"] for y in yogas["met"] if planet in (y.get("participants") or [])]
        promise.append({
            "planet": planet,
            "house": place.get("house"),
            "sign": place.get("sign"),
            "strong": row.get("strong"),
            "ratio_to_requirement": row.get("ratio_to_requirement"),
            "met_yogas": supportive,
        })
    return {"tool": "get_natal_promise", "planets": promise, "functional_nature": strengths.get("functional_nature")}


def _find_running(periods: list[dict[str, Any]], when: datetime) -> dict[str, Any] | None:
    stamp = when.isoformat()
    for period in periods:
        start, end = period.get("start"), period.get("end")
        if start and end and start <= stamp < end:
            return period
    return None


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
    transit_at = when.isoformat()
    transit = analysis.transits(spec, transit_at, 1)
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
    pack = psychology_pack(chart, period)
    pack["tool"] = "get_psychology_pack"
    return pack


def get_career_pack_tool(birth: dict[str, Any], settings: dict[str, Any] | None = None) -> dict[str, Any]:
    chart = compute_chart(birth, settings)
    period = get_current_period(birth, settings)
    pack = career_pack(chart, period)
    pack["tool"] = "get_career_pack"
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
}

TOOL_SCHEMAS = [
    {
        "name": name,
        "description": f"JimmyAstroApp chart tool: {name.replace('_', ' ')}. Requires this person's birth details.",
        "inputSchema": {
            "type": "object",
            "properties": {
                "birth": {"type": "object", "description": "Birth date, time, timezone, latitude, longitude"},
                "settings": {"type": "object", "description": "Optional ayanamsa, node, yearModel"},
            },
            "required": ["birth"],
        },
    }
    for name in TOOLS
]


def call_tool(name: str, birth: dict[str, Any], settings: dict[str, Any] | None = None, **kwargs: Any) -> dict[str, Any]:
    if name not in TOOLS:
        raise ValueError(f"Unknown tool: {name}")
    fn = TOOLS[name]
    if name == "get_current_period":
        return fn(birth, settings, at=kwargs.get("at"))
    if name == "check_birth_time_sensitivity":
        return fn(birth, settings, minutes=float(kwargs.get("minutes") or 5))
    return fn(birth, settings)
