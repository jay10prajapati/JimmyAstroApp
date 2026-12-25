"""Original Jyotish-to-coaching notes and psychology/career evidence packs.

These notes are JimmyAstroApp's own wording. They are traditional symbolism
used for self-reflection, not measured psychology or promised events.
"""
from __future__ import annotations

from typing import Any

from .birth import sign_name

PLANET_MIND = {
    "Moon": "feeling, memory, habit, and the need for safety",
    "Mercury": "thinking, speech, learning, and how quickly the mind sorts options",
    "Sun": "will, identity, and the wish to be recognised for one's own work",
    "Mars": "drive, courage, irritation, and the urge to act",
    "Jupiter": "meaning, counsel, teaching, and the search for a wiser frame",
    "Venus": "taste, relating, comfort, and the wish for harmony",
    "Saturn": "caution, duty, delay, and the skill of staying with a hard task",
    "Rahu": "hunger for the unfamiliar, amplification, and restless comparison",
    "Ketu": "withdrawal, pattern-breaking, and skill that feels already known",
}

HOUSE_THEME = {
    1: "self-presentation and vitality",
    2: "speech, values, and stored resources",
    3: "skills, courage, and everyday initiative",
    4: "inner base, home feeling, and emotional rest",
    5: "intelligence, creativity, and discernment",
    6: "effort, obstacles, routines, and problem-solving",
    7: "partnership and the mirror of other people",
    8: "hidden pressure, research, and inner change",
    9: "purpose, teachers, and a larger ethic",
    10: "work, contribution, and public effort",
    11: "gains, networks, and long aims",
    12: "retreat, sleep, release, and unseen costs",
}

CAREER_HINTS = {
    "Sun": "leadership, visibility, administration, or work that needs a clear centre",
    "Moon": "care, public contact, hospitality, or work that tracks people's needs",
    "Mars": "engineering, surgery of problems, sport, operations, or decisive execution",
    "Mercury": "analysis, writing, trade, teaching, coding, or coordination",
    "Jupiter": "teaching, law, counsel, finance ethics, or advisory work",
    "Venus": "design, arts, negotiation, client care, or aesthetic judgement",
    "Saturn": "systems, labour, audit, long projects, or skilled craft",
    "Rahu": "new technology, foreign settings, media, or unconventional paths",
    "Ketu": "research, specialised craft, debugging, or work done quietly",
}


def _house_map(chart: dict[str, Any]) -> dict[str, int]:
    return dict((chart.get("houses_from_references") or {}).get("Asc") or {})


def _strong_planets(chart: dict[str, Any]) -> list[dict[str, Any]]:
    planets = ((chart.get("shadbala") or {}).get("planets")) or {}
    rows = []
    for planet, row in planets.items():
        ratio = row.get("ratio_to_requirement")
        if ratio is None:
            continue
        rows.append({"planet": planet, "ratio": ratio, "strong": ratio >= 1})
    rows.sort(key=lambda r: r["ratio"], reverse=True)
    return rows


def _citation(label: str, detail: str) -> dict[str, str]:
    return {"label": label, "detail": detail}


def _karaka_name(karakas: dict[str, Any], code: str) -> str:
    for planet, row in karakas.items():
        if isinstance(row, dict) and row.get("karaka") == code:
            return str(planet)
        if row == code:
            return str(planet)
    value = karakas.get(code) or karakas.get("Amatyakaraka")
    return str(value) if value and not isinstance(value, dict) else "unavailable"


def psychology_pack(chart: dict[str, Any], period: dict[str, Any] | None = None) -> dict[str, Any]:
    houses = _house_map(chart)
    positions = chart["positions"]
    moon = positions["Moon"]
    mercury = positions["Mercury"]
    lagna = positions["Asc"]
    moon_nak = (moon.get("nakshatra") or {}).get("name")
    strengths = _strong_planets(chart)
    strong = [r for r in strengths if r["strong"]]
    weak = [r for r in strengths if not r["strong"]]
    citations = [
        _citation("Lagna", f"{sign_name(lagna.get('sign'))} rising"),
        _citation("Moon", f"{sign_name(moon.get('sign'))}, {moon_nak or 'nakshatra unknown'}, house {houses.get('Moon')}"),
        _citation("Mercury", f"{sign_name(mercury.get('sign'))}, house {houses.get('Mercury')}"),
        _citation("4th house theme", HOUSE_THEME[4]),
        _citation("5th house theme", HOUSE_THEME[5]),
    ]
    if period and period.get("mahadasha"):
        citations.append(_citation(
            "Current dasha",
            f"{period['mahadasha']['lord']} / {(period.get('antardasha') or {}).get('lord')}",
        ))
    mind = {
        "lagna_sign": sign_name(lagna.get("sign")),
        "moon_sign": sign_name(moon.get("sign")),
        "moon_nakshatra": moon_nak,
        "moon_house": houses.get("Moon"),
        "mercury_sign": sign_name(mercury.get("sign")),
        "mercury_house": houses.get("Mercury"),
        "feeling_style": PLANET_MIND["Moon"],
        "thinking_style": PLANET_MIND["Mercury"],
        "inner_base": f"4th house: {HOUSE_THEME[4]}",
        "discernment": f"5th house: {HOUSE_THEME[5]}",
    }
    friction = []
    for row in weak[:3]:
        planet = row["planet"]
        friction.append({
            "planet": planet,
            "why": f"{planet} is below the Shadbala requirement in this calculation profile",
            "theme": PLANET_MIND.get(planet),
            "house": houses.get(planet),
        })
    compensating = []
    for row in strong[:3]:
        planet = row["planet"]
        compensating.append({
            "planet": planet,
            "why": f"{planet} meets or exceeds the Shadbala requirement",
            "use": PLANET_MIND.get(planet),
            "house": houses.get(planet),
        })
    scale = {
        "mind_emotion": {"anchor": "Moon", "note": PLANET_MIND["Moon"]},
        "focus": {"anchor": "Mercury", "note": PLANET_MIND["Mercury"]},
        "drive": {"anchor": "Mars", "note": PLANET_MIND["Mars"]},
        "skill": {"anchor": "3rd and 5th houses", "note": f"{HOUSE_THEME[3]}; {HOUSE_THEME[5]}"},
        "stress_load": {"anchor": "Saturn and 6th/8th themes", "note": f"{PLANET_MIND['Saturn']}; {HOUSE_THEME[6]}"},
    }
    return {
        "mind": mind,
        "scale": scale,
        "strengths": compensating,
        "friction": friction,
        "working_now": compensating[:2],
        "current_period": None if not period else {
            "mahadasha": period.get("mahadasha"),
            "antardasha": period.get("antardasha"),
        },
        "citations": citations,
        "disclaimer": "This is a traditional chart reflection for self-understanding, not a clinical psychology score or diagnosis.",
    }


def career_pack(chart: dict[str, Any], period: dict[str, Any] | None = None) -> dict[str, Any]:
    houses = _house_map(chart)
    strengths = _strong_planets(chart)
    karakas = chart.get("chara_karakas") or {}
    d10 = ((chart.get("divisional_charts") or {}).get("D10") or {}).get("signs") or {}
    d24 = ((chart.get("divisional_charts") or {}).get("D24") or {}).get("signs") or {}
    skills = []
    for row in strengths[:4]:
        planet = row["planet"]
        skills.append({
            "planet": planet,
            "strong": row["strong"],
            "house": houses.get(planet),
            "career_hint": CAREER_HINTS.get(planet),
            "d10_sign": sign_name(d10.get(planet)) if d10.get(planet) else None,
        })
    tenth_occupants = [p for p, h in houses.items() if h == 10]
    citations = [
        _citation("10th house", f"occupants: {', '.join(tenth_occupants) or 'none'}; theme: {HOUSE_THEME[10]}"),
        _citation("3rd house", HOUSE_THEME[3]),
        _citation("Amatyakaraka", _karaka_name(karakas, "AmK")),
        _citation("D10 lagna", sign_name(d10.get("Asc")) if d10.get("Asc") else "unavailable"),
        _citation("D24 lagna", sign_name(d24.get("Asc")) if d24.get("Asc") else "unavailable"),
    ]
    return {
        "skills": skills,
        "work_style": CAREER_HINTS.get((strengths[0]["planet"] if strengths else "Mercury")),
        "tenth_house_occupants": tenth_occupants,
        "learning_chart": {"d24_asc": sign_name(d24.get("Asc")) if d24.get("Asc") else None},
        "career_chart": {"d10_asc": sign_name(d10.get("Asc")) if d10.get("Asc") else None},
        "chara_karakas": karakas,
        "current_period": None if not period else {
            "mahadasha": period.get("mahadasha"),
            "antardasha": period.get("antardasha"),
        },
        "citations": citations,
        "disclaimer": "Career notes are chart-based coaching prompts, not a job guarantee or financial advice.",
    }
