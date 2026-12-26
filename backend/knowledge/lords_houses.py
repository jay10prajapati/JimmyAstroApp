"""Classical Parashari house-lord-in-house meanings (12 x 12 = 144 entries).

Synthesised from BPHS ch. 24 (Bhavadhipati Phala). Original concise wording.
Always read together with dignity, Shadbala, aspects, and D-chart confirmation.
SPDX-License-Identifier: AGPL-3.0-or-later
"""
from __future__ import annotations

HOUSE_DOMAIN = {
    1: "self, vitality, and direction",
    2: "speech, family, and stored resources",
    3: "courage, skills, and everyday effort",
    4: "home, inner base, and emotional rest",
    5: "intelligence, creativity, and discernment",
    6: "effort, problem-solving, and routines",
    7: "partnership, spouse, and agreements",
    8: "depth, research, and inner change",
    9: "dharma, fortune, mentors, and purpose",
    10: "career, contribution, and public role",
    11: "gains, networks, and long-term aims",
    12: "retreat, foreign ties, and release",
}

TARGET_EFFECT = {
    1: "directly shapes personal identity, vitality, and hands-on initiative",
    2: "ties closely to speech, family values, and accumulated resources",
    3: "expresses through personal effort, skills, writing, and everyday initiative",
    4: "anchors in home life, emotional peace, property, and foundational learning",
    5: "manifests through creativity, intellect, discernment, and teaching",
    6: "develops through service, structured routines, competition, and problem-solving",
    7: "plays out through partnerships, clients, negotiation, and public mirror",
    8: "undergoes deep change, research, hidden growth, and resilience testing",
    9: "aligns with principles, mentors, higher learning, and long-term fortune",
    10: "becomes central to career, public responsibility, and visible work",
    11: "connects to gains, supportive communities, scale, and long-horizon goals",
    12: "works quietly through privacy, foreign/remote contexts, rest, or letting go",
}


def get_lord_in_house(owned_house: int, placed_house: int | None, lord_planet: str | None = None) -> dict[str, str] | None:
    if not placed_house or owned_house not in HOUSE_DOMAIN or placed_house not in TARGET_EFFECT:
        return None
    label = f"{owned_house}th lord"
    if owned_house == 1:
        label = "1st (Lagna) lord"
    elif owned_house == 2:
        label = "2nd lord"
    elif owned_house == 3:
        label = "3rd lord"
    who = f"{lord_planet} ({label})" if lord_planet else label
    meaning = f"{who} carries themes of {HOUSE_DOMAIN[owned_house]} into the {placed_house}th house — so this area {TARGET_EFFECT[placed_house]}."
    return {
        "owned_house": str(owned_house),
        "placed_house": str(placed_house),
        "planet": lord_planet or "",
        "meaning": meaning,
        "source": f"BPHS ch. 24 (lord of {owned_house} in house {placed_house})",
    }
