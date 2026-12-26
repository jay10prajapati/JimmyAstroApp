"""7-Layer Chart Synthesis Ledger for JimmyAstroApp.

Assembles all classical Parashari evidence from vedic_toolkit.analysis BEFORE
any interpretation rule fires, preserving conflicts, exceptions, pending ties,
and birth-time sensitivity flags instead of hiding them behind a black-box score.
SPDX-License-Identifier: AGPL-3.0-or-later
"""
from __future__ import annotations

from typing import Any

from vedic_toolkit import core as c
from vedic_toolkit.interpretation import functional_nature

from .birth import sign_name
from .promise import chain_promise, natal_promise

KEY_VARGAS = ("D1", "D2", "D9", "D10", "D20", "D24", "D27")
PLANETS = ("Sun", "Moon", "Mars", "Mercury", "Jupiter", "Venus", "Saturn", "Rahu", "Ketu")
DOMAIN_VARGAS: dict[str, list[str]] = {
    "core": ["D1", "D9"],
    "mind": ["D1", "D27"],
    "career": ["D1", "D10", "D24"],
    "relationships": ["D1", "D9"],
    "wealth_dharma": ["D1", "D2", "D20"],
    "timing": ["D1"],
}
DOMAIN_HOUSES: dict[str, list[int]] = {
    "core": [1, 5, 9],
    "mind": [1, 4, 5],
    "career": [3, 6, 10, 11],
    "relationships": [7],
    "wealth_dharma": [2, 9, 11, 12],
    "timing": [1, 10],
}


def _sign_index(code_or_idx: Any) -> int:
    if isinstance(code_or_idx, int):
        return code_or_idx % 12
    if isinstance(code_or_idx, str) and code_or_idx in c.SIGNS:
        return c.SIGNS.index(code_or_idx)
    return 0


def _deg_in_sign(pos: dict[str, Any]) -> float:
    return float(pos.get("longitude", 0.0)) % 30.0


def _orb_within_sign(pos_a: dict[str, Any], pos_b: dict[str, Any]) -> float:
    return round(abs(_deg_in_sign(pos_a) - _deg_in_sign(pos_b)), 2)


def _saturn_phase(natal_moon_sign: int, transit_saturn_sign: int | None) -> str | None:
    if transit_saturn_sign is None:
        return None
    house = c.count(natal_moon_sign, transit_saturn_sign)
    if house == 12:
        return "sade_sati_rising"
    if house == 1:
        return "sade_sati_peak"
    if house == 2:
        return "sade_sati_setting"
    if house == 8:
        return "ashtama_shani"
    if house == 4:
        return "ardhashtama_shani"
    return "none"


def _build_dispositor_chains(signs: dict[str, int]) -> dict[str, list[str]]:
    chains: dict[str, list[str]] = {}
    for planet in PLANETS:
        seen: list[str] = [planet]
        curr = planet
        for _ in range(9):
            nxt = c.LORDS[signs[curr]]
            if nxt == curr or nxt in seen:
                if nxt not in seen:
                    seen.append(nxt)
                break
            seen.append(nxt)
            curr = nxt
        chains[planet] = seen
    return chains


def _extract_yoga_review(chart: dict[str, Any]) -> dict[str, Any]:
    raw_review = chart.get("yoga_review") or {}
    pending_tie = raw_review.get("status") == "pending_mercury_nature"
    if pending_tie:
        return {
            "pending_mercury_nature": True,
            "scope": raw_review.get("scope"),
            "interactions": [],
            "raaja_magnitude": [],
            "catalog_review": raw_review.get("catalog_review"),
            "scenarios": list((raw_review.get("nature_scenarios") or {}).keys()),
        }
    return {
        "pending_mercury_nature": False,
        "interactions": raw_review.get("interactions") or [],
        "raaja_magnitude": raw_review.get("raaja_magnitude") or [],
        "catalog_review": raw_review.get("catalog_review"),
        "scenarios": [],
    }


def _dignity_status(dignity: str) -> str:
    if dignity in ("exalted", "moolatrikona", "own", "great_friend", "friend"):
        return "strong"
    if dignity in ("debilitated", "great_enemy", "enemy"):
        return "weak"
    return "neutral"


def build_synthesis_ledger(
    chart: dict[str, Any],
    period: dict[str, Any] | None = None,
    sensitivity: dict[str, Any] | None = None,
    varshaphal: dict[str, Any] | None = None,
) -> dict[str, Any]:
    """Build the complete 7-Layer Chart Synthesis Ledger."""
    positions = chart["positions"]
    signs = {p: _sign_index(positions[p]["sign"]) for p in ("Asc",) + PLANETS}
    asc_sign = signs["Asc"]
    moon_sign = signs["Moon"]
    sun_lon = float(positions["Sun"]["longitude"])
    moon_lon = float(positions["Moon"]["longitude"])
    waxing = 0.0 < ((moon_lon - sun_lon) % 360.0) < 180.0

    # --- Layer 1: Placement & Birth-Time Stability ---
    unstable_map = (sensitivity or {}).get("unstable_varga_placements") or {}
    div_charts = chart.get("divisional_charts") or {}
    houses_from = chart.get("houses_from_references") or {}
    asc_houses = houses_from.get("Asc") or {}
    moon_houses = houses_from.get("Moon") or {}
    sun_houses = houses_from.get("Sun") or {}

    cusp_warnings: list[dict[str, Any]] = []
    placements: dict[str, dict[str, Any]] = {}
    for body in ("Asc",) + PLANETS:
        pos = positions[body]
        deg = _deg_in_sign(pos)
        near_cusp = deg < 3.0 or deg > 27.0
        if near_cusp and body != "Asc":
            cusp_warnings.append({
                "planet": body,
                "sign": sign_name(signs[body]),
                "degree_in_sign": round(deg, 2),
                "note": "Within 3° of sign boundary; house placement may shift under Bhava Chalit / unequal house systems.",
            })
        varga_signs = {
            v: sign_name((div_charts.get(v) or {}).get("signs", {}).get(body))
            for v in KEY_VARGAS
        }
        unstable_vargas = [v for v, changes in unstable_map.items() if body in changes]
        nak = pos.get("nakshatra") or {}
        placements[body] = {
            "sign": sign_name(signs[body]),
            "sign_code": c.SIGNS[signs[body]],
            "sign_index": signs[body],
            "degree_in_sign": round(deg, 2),
            "longitude": round(float(pos.get("longitude", 0.0)), 4),
            "house_from_lagna": asc_houses.get(body),
            "house_from_moon": moon_houses.get(body),
            "house_from_sun": sun_houses.get(body),
            "nakshatra": nak.get("name") if isinstance(nak, dict) else None,
            "pada": nak.get("pada") if isinstance(nak, dict) else None,
            "nakshatra_lord": nak.get("lord") if isinstance(nak, dict) else None,
            "retrograde": bool(pos.get("retrograde")),
            "near_cusp": near_cusp,
            "vargas": varga_signs,
            "unstable_vargas": unstable_vargas,
        }

    # --- Layer 2: Lordship & Functional Role ---
    fn = functional_nature(signs, waxing)
    promise_map = natal_promise(chart)
    badhaka_sign_code = chart.get("badhaka_sign")
    badhaka_idx = _sign_index(badhaka_sign_code) if badhaka_sign_code else c.badhaka(asc_sign)
    badhaka_lord = c.LORDS[badhaka_idx]
    maraka_lords = sorted({c.LORDS[(asc_sign + 1) % 12], c.LORDS[(asc_sign + 6) % 12]})

    lordship_roles: dict[str, dict[str, Any]] = {}
    for planet in PLANETS:
        pr = promise_map[planet]
        row: dict[str, Any] = {
            "role": pr["role"],
            "yogakaraka": pr["yogakaraka"],
            "houses_owned": pr["rules"],
            "vipareeta": pr["vipareeta"],
            "is_badhaka_lord": planet == badhaka_lord,
            "is_maraka_lord": planet in maraka_lords,
            "promise_score": pr["score"],
            "promise_effect": pr["effect"],
        }
        if planet in ("Rahu", "Ketu"):
            disp = c.LORDS[signs[planet]]
            row["dispositor"] = disp
            row["co_occupants"] = [p for p in PLANETS if p != planet and signs[p] == signs[planet]]
        lordship_roles[planet] = row

    # --- Layer 3: Dignity & Strength ---
    shadbala_planets = ((chart.get("shadbala") or {}).get("planets")) or {}
    comb_map = chart.get("combustion") or {}
    age_avasthas = chart.get("age_avasthas") or {}
    avastha_planets = ((chart.get("avasthas") or {}).get("planets")) or {}
    activity_avasthas = chart.get("activity_avasthas") or {}
    vimsopaka = chart.get("vimsopaka") or {}
    av = chart.get("ashtakavarga") or {}
    sav = av.get("SAV") or []
    bav = av.get("BAV") or {}

    strengths: dict[str, dict[str, Any]] = {}
    for planet in PLANETS:
        sb_row = shadbala_planets.get(planet) or {}
        ratio = sb_row.get("ratio_to_requirement")
        comb = comb_map.get(planet) or {}
        av_row = avastha_planets.get(planet) or {}
        sign_idx = signs[planet]
        strengths[planet] = {
            "dignity": promise_map[planet]["dignity"],
            "dignity_status": _dignity_status(promise_map[planet]["dignity"]),
            "combust": bool(comb.get("combust")),
            "combust_orb": comb.get("separation_deg") or comb.get("orb"),
            "shadbala_ratio": round(float(ratio), 3) if ratio is not None else None,
            "shadbala_strong": (float(ratio) >= 1.0) if ratio is not None else None,
            "age_avastha": age_avasthas.get(planet),
            "alertness": av_row.get("alertness"),
            "moods": av_row.get("moods") or [],
            "activity_avastha": activity_avasthas.get(planet),
            "vimsopaka_dasavarga": ((vimsopaka.get("dasavarga") or {}).get(planet)),
            "bav_in_sign": (bav.get(planet) or [None] * 12)[sign_idx] if isinstance(bav.get(planet), list) else None,
            "sav_in_sign": sav[sign_idx] if isinstance(sav, list) and len(sav) == 12 else None,
        }

    # --- Layer 4: Interactions ---
    graha_aspects_raw = chart.get("graha_aspects") or {}
    rasi_aspects_raw = chart.get("rasi_aspects") or {}
    conjunctions: list[dict[str, Any]] = []
    graha_aspect_pairs: list[dict[str, Any]] = []
    for i, p in enumerate(PLANETS):
        for q in PLANETS[i + 1 :]:
            if signs[p] == signs[q]:
                conjunctions.append({
                    "planets": [p, q],
                    "sign": sign_name(signs[p]),
                    "house": asc_houses.get(p),
                    "orb_deg": _orb_within_sign(positions[p], positions[q]),
                })
        p_aspected_signs = {_sign_index(s) for s in (graha_aspects_raw.get(p) or [])}
        for q in PLANETS:
            if p == q:
                continue
            if signs[q] in p_aspected_signs:
                q_aspected_signs = {_sign_index(s) for s in (graha_aspects_raw.get(q) or [])}
                graha_aspect_pairs.append({
                    "from": p,
                    "to": q,
                    "mutual": signs[p] in q_aspected_signs,
                    "orb_deg": _orb_within_sign(positions[p], positions[q]),
                })

    exchanges = (chart.get("structural_features") or {}).get("sign_exchanges") or []
    dispositor_chains = _build_dispositor_chains(signs)

    # --- Layer 5: Yogas & Exceptions ---
    yogas_rules = ((chart.get("yogas") or {}).get("rules")) or []
    met_yogas = [
        {
            "name": row.get("name"),
            "category": row.get("category"),
            "participants": row.get("participants") or [],
            "status": row.get("status"),
        }
        for row in yogas_rules
        if row.get("status") == "conditions_met"
    ]
    yoga_review = _extract_yoga_review(chart)

    # --- Layer 6: 3-Frame Multi-Layer Confirmation ---
    domain_confirmation: dict[str, dict[str, Any]] = {}
    for domain, vargas in DOMAIN_VARGAS.items():
        houses = DOMAIN_HOUSES[domain]
        house_lords = [c.LORDS[(asc_sign + h - 1) % 12] for h in houses]
        unique_lords = list(dict.fromkeys(house_lords))
        supporting: list[str] = []
        contradicting: list[str] = []
        for lord in unique_lords:
            pr = promise_map[lord]
            st = strengths[lord]
            if pr["effect"] > 0:
                supporting.append(f"{lord} (lord of {', '.join(map(str, pr['rules']))}) has supportive promise ({pr['score']:+.2f})")
            elif pr["effect"] < 0:
                contradicting.append(f"{lord} (lord of {', '.join(map(str, pr['rules']))}) faces challenge ({pr['score']:+.2f})")
            if st["combust"]:
                contradicting.append(f"{lord} is combust")
            if st["dignity"] == "debilitated":
                contradicting.append(f"{lord} is debilitated in {placements[lord]['sign']}")
            elif st["dignity"] in ("exalted", "own", "moolatrikona"):
                supporting.append(f"{lord} has strong dignity ({st['dignity']})")
            if any(h in houses for h in pr["rules"]) and (asc_houses.get(lord) in (6, 8, 12)) and not pr["vipareeta"]:
                contradicting.append(f"{lord} placed in dusthana house {asc_houses.get(lord)}")

        unstable = sorted({v for v in vargas if v in unstable_map and ("Asc" in unstable_map[v] or any(l in unstable_map[v] for l in unique_lords))})
        tags: list[str] = []
        if supporting and not contradicting:
            tags.append("converging")
        elif supporting and contradicting:
            tags.append("mixed")
        elif contradicting and not supporting:
            tags.append("conflicting")
        else:
            tags.append("mixed")
        if unstable:
            tags.append("time_sensitive")
        if yoga_review["pending_mercury_nature"] and "Mercury" in unique_lords:
            tags.append("pending_tie")

        domain_confirmation[domain] = {
            "frames_checked": ["D1_lagna", "chandra_lagna"] + vargas[1:],
            "houses": houses,
            "house_lords": unique_lords,
            "sav_by_house": {
                str(h): sav[(asc_sign + h - 1) % 12]
                for h in houses
                if isinstance(sav, list) and len(sav) == 12
            },
            "supporting": supporting,
            "contradicting": contradicting,
            "status_tags": tags,
            "unstable_vargas": unstable,
        }

    # --- Layer 7: Timing Activation ---
    timing: dict[str, Any] = {
        "mahadasha": None,
        "antardasha": None,
        "pratyantardasha": None,
        "chain_promise": None,
        "saturn_phase": None,
        "transits": {},
        "varshaphal": None,
    }
    if period:
        maha = period.get("mahadasha")
        antara = period.get("antardasha")
        prat = period.get("pratyantardasha")
        chain = [x["lord"] for x in (maha, antara, prat) if x and x.get("lord")]
        transits = period.get("transits") or {}
        sat_sign_name = ((transits.get("Saturn") or {}).get("sign"))
        sat_sign_idx = None
        if sat_sign_name:
            names = ("Aries", "Taurus", "Gemini", "Cancer", "Leo", "Virgo", "Libra", "Scorpio", "Sagittarius", "Capricorn", "Aquarius", "Pisces")
            if sat_sign_name in names:
                sat_sign_idx = names.index(sat_sign_name)
        timing.update({
            "at": period.get("at"),
            "year_model": period.get("year_model"),
            "mahadasha": maha,
            "antardasha": antara,
            "pratyantardasha": prat,
            "chain_promise": chain_promise(promise_map, chain, positions) if len(chain) >= 2 else None,
            "saturn_phase": _saturn_phase(moon_sign, sat_sign_idx),
            "transits": transits,
        })
    if varshaphal:
        timing["varshaphal"] = {
            "completed_years": (varshaphal.get("return_details") or {}).get("completed_years"),
            "year_lord_candidates": varshaphal.get("year_lord_candidates"),
            "lagna": sign_name((varshaphal.get("positions") or {}).get("Asc", {}).get("sign")),
        }

    return {
        "schema_version": "1.0",
        "layers": {
            "1_placement_stability": {
                "lagna": placements["Asc"],
                "planets": {p: placements[p] for p in PLANETS},
                "unstable_varga_placements": unstable_map,
                "bhava_chalit_cusp_warnings": cusp_warnings,
            },
            "2_lordship_functional": {
                "functional_nature": fn,
                "badhaka_sign": sign_name(badhaka_idx),
                "badhaka_lord": badhaka_lord,
                "maraka_lords": maraka_lords,
                "planets": lordship_roles,
                "chara_karakas": chart.get("chara_karakas"),
            },
            "3_dignity_strength": {
                "planets": strengths,
                "sav_by_sign": {sign_name(i): sav[i] for i in range(12)} if isinstance(sav, list) and len(sav) == 12 else {},
            },
            "4_interactions": {
                "conjunctions": conjunctions,
                "graha_aspects": graha_aspect_pairs,
                "rasi_aspects": rasi_aspects_raw,
                "sign_exchanges": exchanges,
                "argala_by_house": chart.get("argala_by_house") or {},
                "dispositor_chains": dispositor_chains,
            },
            "5_yogas_exceptions": {
                "met_count": len(met_yogas),
                "met": met_yogas,
                "yoga_review": yoga_review,
            },
            "6_confirmation": domain_confirmation,
            "7_timing_activation": timing,
        },
        "promise": promise_map,
        "calculation_settings": chart.get("calculation_settings"),
        "warnings": chart.get("warnings") or [],
    }
