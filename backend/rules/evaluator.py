"""Deterministic evaluator for JimmyAstroApp Parashari rule packs.

Evaluates declarative JSON rules against the 7-Layer Chart Synthesis Ledger,
attaching explicit supporting vs. contradicting factors, cancellation flags,
pending Mercury nature ties, and ±5 min birth-time sensitivity warnings.
SPDX-License-Identifier: AGPL-3.0-or-later
"""
from __future__ import annotations

import json
from pathlib import Path
from typing import Any

from .schema import VALID_DOMAINS, RuleDefinition, RuleFinding

PACKS_DIR = Path(__file__).resolve().parent / "packs"
_CACHE: dict[str, list[RuleDefinition]] = {}


def load_rules(domain: str | None = None) -> list[RuleDefinition]:
    if not _CACHE:
        for dom in VALID_DOMAINS:
            path = PACKS_DIR / f"{dom}.json"
            if not path.exists():
                _CACHE[dom] = []
                continue
            payload = json.loads(path.read_text(encoding="utf-8"))
            rows = payload.get("rules") if isinstance(payload, dict) else payload
            _CACHE[dom] = [RuleDefinition.from_dict(item) for item in (rows or [])]
    if domain is None:
        out: list[RuleDefinition] = []
        for dom in VALID_DOMAINS:
            out.extend(_CACHE.get(dom, []))
        return out
    return list(_CACHE.get(domain, []))


def _house_lord(ledger: dict[str, Any], house: int) -> str | None:
    l1 = ledger["layers"]["1_placement_stability"]
    asc_idx = l1["lagna"]["sign_index"]
    from vedic_toolkit import core as c
    return c.LORDS[(asc_idx + house - 1) % 12]


def _resolve_planet(ledger: dict[str, Any], ref: str) -> str | None:
    if ref.startswith("lord_"):
        try:
            return _house_lord(ledger, int(ref.split("_", 1)[1]))
        except ValueError:
            return None
    if ref == "atmakaraka" or ref == "amatyakaraka":
        karakas = ledger["layers"]["2_lordship_functional"].get("chara_karakas") or {}
        code = "AK" if ref == "atmakaraka" else "AmK"
        for k, v in karakas.items():
            if isinstance(v, dict) and v.get("karaka") == code:
                return str(k)
            if v == code:
                return str(k)
        return None
    return ref


def _eval_predicate(cond: dict[str, Any], ledger: dict[str, Any]) -> bool:
    if not cond:
        return False
    op = cond.get("op")
    if op == "all":
        return all(_eval_predicate(sub, ledger) for sub in (cond.get("items") or []))
    if op == "any":
        return any(_eval_predicate(sub, ledger) for sub in (cond.get("items") or []))
    if op == "not":
        return not _eval_predicate(cond.get("item") or {}, ledger)

    l1 = ledger["layers"]["1_placement_stability"]
    l2 = ledger["layers"]["2_lordship_functional"]
    l3 = ledger["layers"]["3_dignity_strength"]
    l4 = ledger["layers"]["4_interactions"]
    l5 = ledger["layers"]["5_yogas_exceptions"]
    l7 = ledger["layers"]["7_timing_activation"]
    planets = l1["planets"]

    if op == "planet_in_houses":
        p = _resolve_planet(ledger, str(cond["planet"]))
        if not p or p not in planets:
            return False
        ref = str(cond.get("from") or "lagna")
        key = {"lagna": "house_from_lagna", "moon": "house_from_moon", "sun": "house_from_sun"}.get(ref, "house_from_lagna")
        return planets[p].get(key) in set(cond.get("houses") or [])

    if op == "planet_dignity_in":
        p = _resolve_planet(ledger, str(cond["planet"]))
        if not p or p not in l3["planets"]:
            return False
        return l3["planets"][p].get("dignity") in set(cond.get("dignities") or [])

    if op == "planet_shadbala_strong":
        p = _resolve_planet(ledger, str(cond["planet"]))
        if not p or p not in l3["planets"]:
            return False
        return bool(l3["planets"][p].get("shadbala_strong")) is bool(cond.get("value", True))

    if op == "planet_combust":
        p = _resolve_planet(ledger, str(cond["planet"]))
        if not p or p not in l3["planets"]:
            return False
        return bool(l3["planets"][p].get("combust")) is bool(cond.get("value", True))

    if op == "planet_retrograde":
        p = _resolve_planet(ledger, str(cond["planet"]))
        if not p or p not in planets:
            return False
        return bool(planets[p].get("retrograde")) is bool(cond.get("value", True))

    if op == "planet_is_yogakaraka":
        p = _resolve_planet(ledger, str(cond["planet"]))
        return bool(p and p in l2["planets"] and l2["planets"][p].get("yogakaraka"))

    if op == "planet_functional_role":
        p = _resolve_planet(ledger, str(cond["planet"]))
        if not p or p not in l2["planets"]:
            return False
        return l2["planets"][p].get("role") in set(cond.get("roles") or [])

    if op == "planet_vipareeta":
        p = _resolve_planet(ledger, str(cond["planet"]))
        return bool(p and p in l2["planets"] and l2["planets"][p].get("vipareeta"))

    if op == "has_yoga":
        target = str(cond["name"]).lower()
        return any(str(y.get("name") or "").lower() == target for y in l5["met"])

    if op == "has_any_yoga_in_category":
        cat = str(cond["category"]).lower()
        return any(str(y.get("category") or "").lower() == cat for y in l5["met"])

    if op == "has_sign_exchange":
        return bool(l4.get("sign_exchanges"))

    if op == "lords_conjunct":
        p1 = _resolve_planet(ledger, str(cond["a"]))
        p2 = _resolve_planet(ledger, str(cond["b"]))
        if not p1 or not p2 or p1 == p2:
            return False
        return any(set(c_row["planets"]) == {p1, p2} for c_row in l4["conjunctions"])

    if op == "planet_aspects_planet":
        src = _resolve_planet(ledger, str(cond["from"]))
        dst = _resolve_planet(ledger, str(cond["to"]))
        if not src or not dst or src == dst:
            return False
        return any(a["from"] == src and a["to"] == dst for a in l4["graha_aspects"])

    if op == "sav_house_at_least":
        house = int(cond["house"])
        threshold = int(cond["min"])
        asc_idx = l1["lagna"]["sign_index"]
        from vedic_toolkit import core as c
        from ..birth import sign_name
        sign = sign_name((asc_idx + house - 1) % 12)
        val = (l3.get("sav_by_sign") or {}).get(sign)
        return val is not None and int(val) >= threshold

    if op == "saturn_phase_in":
        return l7.get("saturn_phase") in set(cond.get("phases") or [])

    if op == "dasha_lord_role":
        level = str(cond.get("level") or "mahadasha")
        row = l7.get(level) or {}
        lord = row.get("lord")
        if not lord or lord not in l2["planets"]:
            return False
        return l2["planets"][lord].get("role") in set(cond.get("roles") or [])

    if op == "dasha_chain_effect":
        cp = l7.get("chain_promise") or {}
        return cp.get("effect") == int(cond.get("effect", 1))

    if op == "transit_in_houses_from_moon":
        p = str(cond["planet"])
        row = (l7.get("transits") or {}).get(p) or {}
        return row.get("house_from_moon") in set(cond.get("houses") or [])

    if op == "has_pending_mercury_tie":
        return bool((l5.get("yoga_review") or {}).get("pending_mercury_nature"))

    if op == "always":
        return True

    return False


def _is_varga_sensitive(rule: RuleDefinition, ledger: dict[str, Any]) -> bool:
    unstable = ledger["layers"]["1_placement_stability"].get("unstable_varga_placements") or {}
    return any(v in unstable and bool(unstable[v]) for v in rule.depends_on_varga)


def evaluate_rule(rule: RuleDefinition, ledger: dict[str, Any]) -> RuleFinding | None:
    if not _eval_predicate(rule.condition, ledger):
        return None

    supporting: list[str] = []
    contradicting: list[str] = []
    tags: list[str] = []
    cancelled = False

    # Evaluate strength modifiers
    for mod in rule.strength_modifiers:
        cond = mod.get("when") or {}
        if _eval_predicate(cond, ledger):
            note = str(mod.get("note") or "")
            effect = str(mod.get("effect") or "supporting")
            if effect == "contradicting":
                contradicting.append(note)
            else:
                supporting.append(note)

    # Evaluate classical exceptions / conflicts
    for exc in rule.exceptions_or_conflicts:
        cond = exc.get("when") or {}
        if _eval_predicate(cond, ledger):
            note = str(exc.get("note") or "")
            contradicting.append(note)
            if exc.get("cancels"):
                cancelled = True

    if cancelled:
        tags.append("cancelled")
    elif supporting and contradicting:
        tags.append("mixed")
    elif contradicting and not supporting:
        tags.append("conflicting")
    elif supporting and not contradicting:
        tags.append("converging")
    else:
        tags.append("converging" if rule.polarity == "supportive" else "mixed")

    if _is_varga_sensitive(rule, ledger):
        tags.append("time_sensitive")

    if (ledger["layers"]["5_yogas_exceptions"].get("yoga_review") or {}).get("pending_mercury_nature"):
        if "Mercury" in rule.traditional_text or "Mercury" in rule.coaching_text:
            tags.append("pending_tie")

    return RuleFinding(
        rule_id=rule.id,
        domain=rule.domain,
        title=rule.title,
        polarity=rule.polarity,
        traditional_text=rule.traditional_text,
        coaching_text=rule.coaching_text,
        source=rule.source,
        status_tags=tags,
        supporting_factors=supporting,
        contradicting_factors=contradicting,
        depends_on_varga=rule.depends_on_varga,
    )


def evaluate_domain(domain: str, ledger: dict[str, Any]) -> list[dict[str, Any]]:
    findings: list[dict[str, Any]] = []
    for rule in load_rules(domain):
        hit = evaluate_rule(rule, ledger)
        if hit is not None:
            findings.append(hit.to_dict())
    return findings


def evaluate_all_domains(ledger: dict[str, Any]) -> dict[str, list[dict[str, Any]]]:
    return {dom: evaluate_domain(dom, ledger) for dom in VALID_DOMAINS}
