"""Lightweight Ashta Koota (36-point) Kundli matching for MCP/tool layer.

Based on classical Moon Nakshatra & Rasi comparison (Muhurta Chintamani /
standard Panchang matching tables). Traditional compatibility reflection,
not a guarantee of marital outcome.
SPDX-License-Identifier: AGPL-3.0-or-later
"""
from __future__ import annotations

from typing import Any

from vedic_toolkit import core as c

# Indexed by Nakshatra 0..26 (Ashwini..Revati)
YONI_ANIMAL = (
    "Horse", "Elephant", "Sheep", "Serpent", "Serpent", "Dog", "Cat", "Sheep", "Cat",
    "Rat", "Rat", "Cow", "Buffalo", "Tiger", "Buffalo", "Tiger", "Deer", "Deer",
    "Dog", "Monkey", "Mongoose", "Monkey", "Lion", "Horse", "Lion", "Cow", "Elephant",
)
GANA = (
    "Deva", "Manushya", "Rakshasa", "Manushya", "Deva", "Manushya", "Deva", "Deva", "Rakshasa",
    "Rakshasa", "Manushya", "Manushya", "Deva", "Rakshasa", "Deva", "Rakshasa", "Deva", "Rakshasa",
    "Rakshasa", "Manushya", "Manushya", "Deva", "Rakshasa", "Rakshasa", "Manushya", "Manushya", "Deva",
)
NADI = (
    "Adi", "Madhya", "Antya", "Antya", "Madhya", "Adi", "Adi", "Madhya", "Antya",
    "Antya", "Madhya", "Adi", "Adi", "Madhya", "Antya", "Antya", "Madhya", "Adi",
    "Adi", "Madhya", "Antya", "Antya", "Madhya", "Adi", "Adi", "Madhya", "Antya",
)
# Varna rank by Rasi 0..11 (Aries..Pisces): Brahmin=4, Kshatriya=3, Vaishya=2, Shudra=1
VARNA_RANK = (3, 2, 1, 4, 3, 2, 1, 4, 3, 2, 1, 4)
VARNA_NAMES = {4: "Brahmin", 3: "Kshatriya", 2: "Vaishya", 1: "Shudra"}
VASHYA_GROUP = (
    "Chatushpada", "Chatushpada", "Dwipada", "Jalachara", "Vanachara", "Dwipada",
    "Dwipada", "Keeta", "Dwipada", "Jalachara", "Dwipada", "Jalachara",
)


def _graha_maitri(lord_a: str, lord_b: str) -> float:
    if lord_a == lord_b:
        return 5.0
    a_friend = lord_b in c.FRIENDS.get(lord_a, set())
    b_friend = lord_a in c.FRIENDS.get(lord_b, set())
    a_enemy = lord_b in c.ENEMIES.get(lord_a, set())
    b_enemy = lord_a in c.ENEMIES.get(lord_b, set())
    if a_friend and b_friend:
        return 5.0
    if (a_friend and not b_enemy) or (b_friend and not a_enemy):
        return 4.0
    if (not a_friend and not a_enemy) and (not b_friend and not b_enemy):
        return 3.0
    if (a_friend and b_enemy) or (b_friend and a_enemy):
        return 1.0
    return 0.0


def _bhakoot(sign_a: int, sign_b: int) -> float:
    dist = c.count(sign_a, sign_b)
    if dist in (2, 12, 5, 9, 6, 8):
        return 0.0
    return 7.0


def ashta_koota(moon_a_lon: float, moon_b_lon: float) -> dict[str, Any]:
    sign_a = c.sign(moon_a_lon)
    sign_b = c.sign(moon_b_lon)
    nak_a = c.nakshatra(moon_a_lon)
    nak_b = c.nakshatra(moon_b_lon)
    idx_a = int(nak_a["index"]) - 1
    idx_b = int(nak_b["index"]) - 1

    # 1. Varna (1)
    varna_pts = 1.0 if VARNA_RANK[sign_a] >= VARNA_RANK[sign_b] else 0.0

    # 2. Vashya (2)
    vashya_pts = 2.0 if VASHYA_GROUP[sign_a] == VASHYA_GROUP[sign_b] else 1.0

    # 3. Tara (3)
    tara_ab = ((idx_b - idx_a) % 27) % 9 + 1
    tara_ba = ((idx_a - idx_b) % 27) % 9 + 1
    bad_tara = {3, 5, 7}
    if tara_ab not in bad_tara and tara_ba not in bad_tara:
        tara_pts = 3.0
    elif tara_ab not in bad_tara or tara_ba not in bad_tara:
        tara_pts = 1.5
    else:
        tara_pts = 0.0

    # 4. Yoni (4)
    yoni_pts = 4.0 if YONI_ANIMAL[idx_a] == YONI_ANIMAL[idx_b] else 2.0

    # 5. Graha Maitri (5)
    maitri_pts = _graha_maitri(c.LORDS[sign_a], c.LORDS[sign_b])

    # 6. Gana (6)
    ga, gb = GANA[idx_a], GANA[idx_b]
    if ga == gb:
        gana_pts = 6.0
    elif {ga, gb} == {"Deva", "Manushya"}:
        gana_pts = 5.0
    elif {ga, gb} == {"Manushya", "Rakshasa"}:
        gana_pts = 0.0
    else:
        gana_pts = 1.0

    # 7. Bhakoot (7)
    bhakoot_pts = _bhakoot(sign_a, sign_b)

    # 8. Nadi (8)
    nadi_pts = 8.0 if NADI[idx_a] != NADI[idx_b] else 0.0

    kootas = [
        {"name": "Varna", "points": varna_pts, "max": 1, "a": VARNA_NAMES[VARNA_RANK[sign_a]], "b": VARNA_NAMES[VARNA_RANK[sign_b]]},
        {"name": "Vashya", "points": vashya_pts, "max": 2, "a": VASHYA_GROUP[sign_a], "b": VASHYA_GROUP[sign_b]},
        {"name": "Tara", "points": tara_pts, "max": 3, "a": tara_ab, "b": tara_ba},
        {"name": "Yoni", "points": yoni_pts, "max": 4, "a": YONI_ANIMAL[idx_a], "b": YONI_ANIMAL[idx_b]},
        {"name": "Graha Maitri", "points": maitri_pts, "max": 5, "a": c.LORDS[sign_a], "b": c.LORDS[sign_b]},
        {"name": "Gana", "points": gana_pts, "max": 6, "a": ga, "b": gb},
        {"name": "Bhakoot", "points": bhakoot_pts, "max": 7, "a": c.SIGNS[sign_a], "b": c.SIGNS[sign_b]},
        {"name": "Nadi", "points": nadi_pts, "max": 8, "a": NADI[idx_a], "b": NADI[idx_b]},
    ]
    total = sum(row["points"] for row in kootas)
    return {
        "total": total,
        "max": 36,
        "kootas": kootas,
        "nadi_dosha": nadi_pts == 0.0,
        "bhakoot_dosha": bhakoot_pts == 0.0,
        "note": "Ashta Koota is a traditional Moon-nakshatra check; read together with both full charts (D1 & D9 Navamsa).",
    }
