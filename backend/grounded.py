"""Write a chart-grounded coaching answer without a language model."""
from __future__ import annotations

from typing import Any


def classify(message: str) -> str:
    text = message.lower()
    if any(word in text for word in ("mind", "think", "emotion", "pattern", "psychology")):
        return "mind"
    if any(word in text for word in ("struggle", "struggling", "stuck", "weak", "problem", "anxiety", "fear")):
        return "struggle"
    if any(word in text for word in ("goal", "achieve", "path fits")):
        return "goal"
    if any(word in text for word in ("career", "job", "skill", "profession")):
        return "career"
    if any(word in text for word in ("today", "dasha", "period", "transit", "right now")):
        return "period"
    return "mind"


def _cite_lines(citations: list[dict[str, str]]) -> str:
    return "\n".join(f"- {row['label']}: {row['detail']}" for row in citations)


def write_answer(kind: str, question: str, psychology: dict[str, Any], career: dict[str, Any], period: dict[str, Any]) -> str:
    mind = psychology["mind"]
    strengths = psychology.get("strengths") or []
    friction = psychology.get("friction") or []
    strong_names = ", ".join(row["planet"] for row in strengths) or "the better-supported planets in the chart"
    weak_names = ", ".join(row["planet"] for row in friction) or "no clearly weak Shadbala planet"
    dasha = period.get("mahadasha") or {}
    antara = period.get("antardasha") or {}
    period_line = f"{dasha.get('lord', 'unknown')} mahadasha"
    if antara.get("lord"):
        period_line += f", {antara['lord']} antardasha"

    if kind == "career":
        hints = "; ".join(
            f"{row['planet']} ({'strong' if row['strong'] else 'developing'}): {row['career_hint']}"
            for row in (career.get("skills") or [])[:3]
        )
        body = (
            f"For career, start from what the chart can actually support. {hints}. "
            f"The 10th-house theme is work and contribution. Current timing is {period_line}, "
            "so practise the strongest skill in small public reps rather than waiting for a perfect role."
        )
        citations = career.get("citations") or []
    elif kind == "goal":
        lead = strengths[0]["planet"] if strengths else "your steadiest planet"
        body = (
            f"For the goal you named, use a path that leans on {lead}. "
            f"Strong points in this chart: {strong_names}. "
            f"Build the goal as a weekly practice tied to that strength, and treat {period_line} as the current weather, not a verdict."
        )
        citations = (psychology.get("citations") or []) + (career.get("citations") or [])[:2]
    elif kind == "struggle":
        helper = strengths[0]["planet"] if strengths else "a stronger supporting factor"
        body = (
            f"The struggle can be read against weaker or pressured factors ({weak_names}), "
            f"then answered with a compensating strength ({helper}: {strengths[0]['use'] if strengths else 'steady practice'}). "
            "Do one small action this week that uses the strong point in the same area where the struggle shows up."
        )
        citations = psychology.get("citations") or []
    elif kind == "period":
        body = (
            f"The running period is {period_line}. Read it with the natal chart, not as a standalone omen. "
            f"Use {strong_names} for initiative, and give extra patience where {weak_names} is involved."
        )
        citations = psychology.get("citations") or []
    else:
        body = (
            f"Mind pattern from this chart: Lagna {mind['lagna_sign']}; Moon in {mind['moon_sign']}"
            f"{', ' + mind['moon_nakshatra'] if mind.get('moon_nakshatra') else ''} "
            f"(house {mind.get('moon_house')}); Mercury in {mind['mercury_sign']} (house {mind.get('mercury_house')}). "
            f"Feeling tends to work through {mind['feeling_style']}. Thinking tends to work through {mind['thinking_style']}. "
            f"Usable strengths: {strong_names}."
        )
        citations = psychology.get("citations") or []

    return (
        f"{body}\n\nBased on your chart:\n{_cite_lines(citations)}\n\n"
        f"You asked: {question.strip()}\n\n"
        f"{psychology.get('disclaimer')}"
    )
