"""Plain-English glossary for transliterated Sanskrit Jyotish terms.

SPDX-License-Identifier: AGPL-3.0-or-later
"""
from __future__ import annotations

from typing import Any

GLOSSARY: dict[str, str] = {
    "Lagna": "Ascendant — the zodiac sign rising on the eastern horizon at birth; sets the 1st house.",
    "Rasi": "Zodiac sign (30° division); D1 is the main Rasi birth chart.",
    "Chandra Lagna": "The birth chart read using the Moon's sign as the 1st house (emotional/mental perspective).",
    "Navamsa": "D9 divisional chart (1/9th sign); shows inner strength, dharma, and marriage/partnership.",
    "Dashamsa": "D10 divisional chart (1/10th sign); shows career, public effort, and vocation.",
    "Chaturvimshamsa": "D24 divisional chart (1/24th sign); shows learning, knowledge, and education.",
    "Bhamsha": "D27 divisional chart (1/27th sign); shows strengths, weaknesses, and resilience.",
    "Hora": "D2 divisional chart (1/2 sign); used for wealth and resource themes.",
    "Vimshamsa": "D20 divisional chart (1/20th sign); used for spiritual practice and dharma.",
    "Nakshatra": "One of 27 lunar mansions (13°20' each); refines the Moon's and planets' temperament.",
    "Pada": "Quarter of a Nakshatra (3°20'); links directly to the Navamsa (D9) sign.",
    "Vimshottari": "The primary 120-year Parashari planetary period (dasha) system.",
    "Mahadasha": "Major planetary period (6 to 20 years) setting the broad life chapter.",
    "Antardasha": "Sub-period inside a Mahadasha focusing the chapter's active themes.",
    "Pratyantardasha": "Sub-sub-period inside an Antardasha indicating shorter timing windows.",
    "Shadbala": "Six-fold classical planetary strength score compared against a required minimum ratio.",
    "Vimsopaka": "20-point dignity strength score weighted across multiple divisional charts.",
    "Ashtakavarga": "Point-based strength grid (BAV per planet, SAV total across planets) for houses and transits.",
    "SAV": "Sarvashtakavarga — combined Ashtakavarga bindus (points) in each sign; ~28 is average.",
    "BAV": "Bhinna Ashtakavarga — individual planet's Ashtakavarga bindus (0 to 8) in each sign.",
    "Panchadha Maitri": "Five-fold compound relationship combining natural and temporary planetary friendship.",
    "Avastha": "State or condition of a planet (age, alertness, mood, activity) affecting how cleanly it delivers results.",
    "Combustion": "A planet placed very close to the Sun, weakening its outward expression.",
    "Yogakaraka": "A planet that owns both an angle (kendra: 1,4,7,10) and a trine (trikona: 5,9) for a rising sign.",
    "Functional Benefic": "A planet whose house lordships generally support the rising sign (distinct from natural beneficence).",
    "Functional Malefic": "A planet whose house lordships tend to create friction or challenge for the rising sign.",
    "Vipareeta Raja Yoga": "When a lord of a difficult house (6, 8, or 12) sits in one of those houses, turning hardship into resilience.",
    "Dusthana": "Difficult houses (6th, 8th, 12th) associated with effort, pressure, loss, and transformation.",
    "Kendra": "Angular houses (1st, 4th, 7th, 10th) — pillars of action and visibility.",
    "Trikona": "Trinal houses (1st, 5th, 9th) — houses of grace, purpose, and fortune.",
    "Upachaya": "Growth houses (3rd, 6th, 10th, 11th) that improve with time and consistent effort.",
    "Badhaka": "Classical obstruction house/lord based on whether the Lagna is movable, fixed, or dual.",
    "Maraka": "2nd and 7th houses/lords — traditionally tied to major endings, transitions, or health sensitivity.",
    "Parivartana": "Mutual sign exchange between two planets (each occupies a sign owned by the other).",
    "Drishti": "Planetary or sign aspect — how one planet or sign influences another house or planet.",
    "Argala": "Planetary intervention supporting or obstructing a house from specific relative positions.",
    "Amatyakaraka": "Second-highest degree planet (Jaimini/Parashari karaka) signifying career and advisers.",
    "Atmakaraka": "Highest-degree planet in the chart signifying core soul lessons and self-development.",
    "Gochara": "Current planetary transits read primarily from the natal Moon sign.",
    "Vedha": "Obstruction cancelling a normally supportive or difficult Gochara transit.",
    "Sade Sati": "Saturn's ~7.5-year transit across the 12th, 1st, and 2nd signs from the natal Moon.",
    "Chandrashtama": "The Moon's ~2.25-day transit through the 8th sign from the natal Moon.",
    "Varshaphal": "Annual solar-return chart cast for the moment the Sun returns to its exact natal longitude.",
    "Muntha": "Annual progressed ascendant point in Tajaka/Varshaphal moving one sign per year.",
    "Bhava Chalit": "Unequal house system showing whether a planet near a sign cusp shifts into a neighbouring house.",
    "Dasha": "Planetary time period governing which natal promises become active.",
    "Yoga": "Specific planetary combination or structural pattern in a chart; always read with cancellations and strength.",
}


def get_glossary(term: str | None = None) -> dict[str, Any]:
    if term:
        key = next((k for k in GLOSSARY if k.lower() == term.strip().lower()), None)
        return {"term": key or term, "definition": GLOSSARY[key] if key else None}
    return {"glossary": GLOSSARY, "count": len(GLOSSARY)}
