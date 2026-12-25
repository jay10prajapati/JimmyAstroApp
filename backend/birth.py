"""Convert JimmyAstroApp profile input into the calculation engine birth spec."""
from __future__ import annotations

from typing import Any

TOOLKIT_AYANAMSAS = {"lahiri", "raman", "krishnamurti"}
SIGN_NAMES = (
    "Aries", "Taurus", "Gemini", "Cancer", "Leo", "Virgo",
    "Libra", "Scorpio", "Sagittarius", "Capricorn", "Aquarius", "Pisces",
)
SIGN_CODES = ("Ar", "Ta", "Ge", "Cn", "Le", "Vi", "Li", "Sc", "Sg", "Cp", "Aq", "Pi")


def sign_name(value: Any) -> str:
    if isinstance(value, int):
        return SIGN_NAMES[value % 12]
    if isinstance(value, str) and value in SIGN_CODES:
        return SIGN_NAMES[SIGN_CODES.index(value)]
    return str(value)


def year_model_name(settings: dict[str, Any] | None) -> str:
    model = (settings or {}).get("yearModel") or (settings or {}).get("year_model") or "solar"
    if model in ("savana", "savana360", "book"):
        return "savana360"
    return "365.2425"


def to_engine_spec(birth: dict[str, Any], settings: dict[str, Any] | None = None) -> tuple[dict[str, Any], list[str]]:
    """Return a toolkit birth JSON object and any calculation warnings."""
    warnings: list[str] = []
    settings = settings or {}
    if "datetime" in birth and "latitude" in birth:
        spec = dict(birth)
    else:
        date = birth.get("date")
        time = birth.get("time") or "12:00"
        if not date:
            raise ValueError("Birth input needs date and time, or datetime")
        if len(time) == 5:
            time = f"{time}:00"
        spec = {
            "label": birth.get("name") or birth.get("label") or "Birth chart",
            "datetime": f"{date}T{time}",
            "latitude": birth["latitude"],
            "longitude": birth["longitude"],
        }
        zone = birth.get("timeZone") or birth.get("timezone")
        if zone:
            spec["timezone"] = zone
        if birth.get("fold") in (0, 1):
            spec["fold"] = birth["fold"]

    ayanamsa = settings.get("ayanamsa") or (spec.get("settings") or {}).get("ayanamsa") or "lahiri"
    node = settings.get("node") or (spec.get("settings") or {}).get("node") or "mean"
    if ayanamsa not in TOOLKIT_AYANAMSAS:
        warnings.append(
            f"Ayanamsa '{ayanamsa}' is available in the chart screens; chat calculations use Lahiri for this reply."
        )
        ayanamsa = "lahiri"
    spec["settings"] = {"ayanamsa": ayanamsa, "node": node if node in ("mean", "true") else "mean", "engine": "moshier"}
    return spec, warnings
