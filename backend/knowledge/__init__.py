"""Classical Parashari lookup tables (108 planet-in-house, 144 lord-in-house, 27 nakshatras)."""
from .lords_houses import get_lord_in_house
from .nakshatras import NAKSHATRA_PROFILES, get_nakshatra_profile
from .planets_houses import get_planet_in_house

__all__ = [
    "NAKSHATRA_PROFILES",
    "get_planet_in_house",
    "get_lord_in_house",
    "get_nakshatra_profile",
]
