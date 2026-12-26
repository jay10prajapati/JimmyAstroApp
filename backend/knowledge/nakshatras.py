"""Classical profiles for all 27 Vedic Nakshatras.

Original concise wording grounded in traditional Jyotish symbolism.
SPDX-License-Identifier: AGPL-3.0-or-later
"""
from __future__ import annotations

NAKSHATRA_PROFILES: dict[str, dict[str, str]] = {
    "Aswini": {"lord": "Ketu", "symbol": "Horse's head", "theme": "Swift initiative, healing instinct, pioneering curiosity; watch rushing past follow-through."},
    "Bharani": {"lord": "Venus", "symbol": "Yoni", "theme": "Creative intensity, bearing responsibility, transformation; balance extremes with steady pacing."},
    "Krittika": {"lord": "Sun", "symbol": "Flame / razor", "theme": "Incisive clarity, protective courage, cutting away the unnecessary; soften harshness with care."},
    "Rohini": {"lord": "Moon", "symbol": "Chariot / ox cart", "theme": "Growth, aesthetic taste, nurturing creativity, sensual grounding; guard against over-attachment."},
    "Mrigasira": {"lord": "Mars", "symbol": "Deer's head", "theme": "Curious searching, mental agility, gentle investigation; commit once exploration pays off."},
    "Aardra": {"lord": "Rahu", "symbol": "Teardrop", "theme": "Emotional honesty, analytical depth, clearing storms to renew; give turbulence quiet grounding."},
    "Punarvasu": {"lord": "Jupiter", "symbol": "Quiver of arrows", "theme": "Renewal, resilience, safe return, principled optimism; rebuild patiently after detours."},
    "Pushyami": {"lord": "Saturn", "symbol": "Lotus / circle", "theme": "Steadiness, nourishment, duty, disciplined support; remember to care for yourself too."},
    "Aasresha": {"lord": "Mercury", "symbol": "Coiled serpent", "theme": "Perceptive depth, strategic awareness, subtle psychology; keep trust and boundaries clear."},
    "Makha": {"lord": "Ketu", "symbol": "Royal throne", "theme": "Sense of heritage, self-respect, leadership dignity; pair pride with humble service."},
    "Poorva Phalguni": {"lord": "Venus", "symbol": "Front of hammock", "theme": "Warmth, creative enjoyment, sociability, restorative rest; balance pleasure with discipline."},
    "Uttara Phalguni": {"lord": "Sun", "symbol": "Bed / cot", "theme": "Reliability, fair agreements, structured support, steady alliances; honor mutual commitments."},
    "Hasta": {"lord": "Moon", "symbol": "Open hand", "theme": "Craftsmanship, practical dexterity, clever problem-solving; avoid over-controlling details."},
    "Chitra": {"lord": "Mars", "symbol": "Bright jewel", "theme": "Architectural vision, craftsmanship, desire to shape something lasting and refined."},
    "Swaati": {"lord": "Rahu", "symbol": "Young sprout / wind", "theme": "Independence, diplomacy, adaptability, self-directed growth; keep a steady anchor."},
    "Visaakha": {"lord": "Jupiter", "symbol": "Triumphal arch", "theme": "Focused ambition, long-term determination, purposeful drive; celebrate milestones along the way."},
    "Anooraadha": {"lord": "Saturn", "symbol": "Lotus", "theme": "Devotion, friendship, quiet perseverance, collaborative strength; pace emotional intensity."},
    "Jyeshtha": {"lord": "Mercury", "symbol": "Protective amulet", "theme": "Protective instinct, sharp strategic mind, senior responsibility; share burdens instead of carrying all alone."},
    "Moola": {"lord": "Ketu", "symbol": "Tied roots", "theme": "Getting to root causes, fearless truth-seeking, breaking stale patterns; build gently after uprooting."},
    "Poorvaashaadha": {"lord": "Venus", "symbol": "Winnowing basket", "theme": "Conviction, persuasive warmth, refining what matters; stay open to differing viewpoints."},
    "Uttaraashaadha": {"lord": "Sun", "symbol": "Elephant tusk", "theme": "Enduring integrity, principled persistence, quiet authority built over the long run."},
    "Sravanam": {"lord": "Moon", "symbol": "Ear / three footprints", "theme": "Deep listening, learning by absorption, thoughtful synthesis, calm counsel."},
    "Dhanishtha": {"lord": "Mars", "symbol": "Drum", "theme": "Rhythm, resourcefulness, energetic collaboration, turning effort into tangible momentum."},
    "Satabhishak": {"lord": "Rahu", "symbol": "Empty circle", "theme": "Independent research, healing insight, systems thinking, privacy; stay connected with trusted peers."},
    "Poorvaabhaadra": {"lord": "Jupiter", "symbol": "Front of funeral cot", "theme": "Idealistic vision, philosophical depth, courageous transformation; ground big ideals in daily steps."},
    "Uttaraabhaadra": {"lord": "Saturn", "symbol": "Back of funeral cot", "theme": "Stillness, deep patience, quiet wisdom, compassionate endurance through cycles."},
    "Revati": {"lord": "Mercury", "symbol": "Fish / drum", "theme": "Empathy, imaginative intelligence, protective guidance, completing cycles gracefully."},
}

_ALIASES = {
    "ashwini": "Aswini",
    "ardra": "Aardra",
    "ashlesha": "Aasresha",
    "pushya": "Pushyami",
    "magha": "Makha",
    "purva phalguni": "Poorva Phalguni",
    "uttara phalguni": "Uttara Phalguni",
    "swati": "Swaati",
    "vishakha": "Visaakha",
    "anuradha": "Anooraadha",
    "mula": "Moola",
    "purva ashadha": "Poorvaashaadha",
    "uttara ashadha": "Uttaraashaadha",
    "shravana": "Sravanam",
    "dhanishta": "Dhanishtha",
    "shatabhisha": "Satabhishak",
    "purva bhadrapada": "Poorvaabhaadra",
    "uttarabhadra": "Uttaraabhaadra",
    "uttara bhadrapada": "Uttaraabhaadra",
}


def get_nakshatra_profile(name: str | None) -> dict[str, str] | None:
    if not name:
        return None
    canonical = _ALIASES.get(name.strip().lower(), name.strip())
    key = next((k for k in NAKSHATRA_PROFILES if k.lower() == canonical.lower()), None)
    if not key:
        return None
    row = NAKSHATRA_PROFILES[key]
    return {"name": key, **row, "source": "Traditional 27 Nakshatra symbolism"}
