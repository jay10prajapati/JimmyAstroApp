"""Write question-specific, dual-mode grounded answers directly from an Evidence Packet."""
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
    if any(word in text for word in ("today", "dasha", "period", "transit", "right now", "sade sati")):
        return "period"
    if any(word in text for word in ("career", "job", "skill", "profession")):
        return "career"
    if any(word in text for word in ("marriage", "married", "wedding", "partner", "relationship", "spouse", "love")):
        return "relationships"
    if any(word in text for word in ("wealth", "money", "finance", "dharma", "purpose", "spiritual")):
        return "wealth_dharma"
    return "mind"


def domains_for_kind(kind: str) -> list[str]:
    mapping = {
        "mind": ["mind", "core"],
        "struggle": ["mind", "core", "timing"],
        "goal": ["career", "core", "timing"],
        "career": ["career", "core"],
        "relationships": ["relationships", "core"],
        "wealth_dharma": ["wealth_dharma", "core"],
        "period": ["timing", "core"],
    }
    return mapping.get(kind, ["mind", "core"])


def _format_planet_section(pd: dict[str, Any]) -> str:
    pl = pd["placement"]
    lr = pd["lordship_role"]
    st = pd["strength"]
    flags = []
    if pl.get("retrograde"):
        flags.append("retrograde")
    if st.get("combust"):
        flags.append("combust")
    if lr.get("yogakaraka"):
        flags.append("Yogakaraka")
    if lr.get("is_badhaka_lord"):
        flags.append("Badhaka lord")
    if pd.get("dasha_active"):
        flags.append("ACTIVE dasha lord")
    flag_str = f" ({', '.join(flags)})" if flags else ""

    lines = [
        f"### {pd['planet']}{flag_str} — {pl['sign']} {pl['degree_in_sign']}° · House {pl['house_from_lagna']} from Lagna (House {pl['house_from_moon']} from Moon)",
        f"- **Nakshatra:** {pl.get('nakshatra') or '—'} (pada {pl.get('pada') or '—'}) · **Dignity:** {st.get('dignity')} · **Shadbala ratio:** {st.get('shadbala_ratio') if st.get('shadbala_ratio') is not None else 'n/a'}",
        f"- **Functional role:** {lr.get('role')} · **Houses owned:** {', '.join(map(str, lr.get('houses_owned') or [])) or 'none (node)'} · **SAV in sign:** {st.get('sav_in_sign') if st.get('sav_in_sign') is not None else 'n/a'}",
    ]
    if pd.get("conjunctions"):
        lines.append("- **Conjunctions:** " + ", ".join(f"{c['with']} ({c['orb_deg']}°)" for c in pd["conjunctions"]))
    if pd.get("aspects_given"):
        lines.append("- **Aspects cast on:** " + ", ".join(pd["aspects_given"]))
    if pd.get("aspects_received"):
        lines.append("- **Aspected by:** " + ", ".join(pd["aspects_received"]))
    if pd.get("dispositor_chain"):
        lines.append("- **Dispositor chain:** " + " → ".join(pd["dispositor_chain"]))
    cph = pd.get("classical_planet_in_house")
    if cph:
        lines.append(f"- **Classical reading ({cph['source']}):** {cph['meaning']}")
    for ln in (pd.get("classical_lord_in_house") or [])[:2]:
        lines.append(f"- **Lordship reading ({ln['source']}):** {ln['meaning']}")
    return "\n".join(lines)


def _format_house_section(hd: dict[str, Any]) -> str:
    occ = ", ".join(hd["occupants"]) if hd["occupants"] else "empty"
    lines = [
        f"- **House {hd['house']} ({hd['sign']}):** lord **{hd['lord']}** placed in House {hd['lord_placed_in_house']} · occupants: {occ} · SAV bindus: {hd['sav_points'] if hd['sav_points'] is not None else 'n/a'}"
    ]
    if hd.get("classical_lord_note"):
        lines.append(f"  - {hd['classical_lord_note']['meaning']} *({hd['classical_lord_note']['source']})*")
    return "\n".join(lines)


def _format_finding(finding: dict[str, Any], mode_preference: str) -> str:
    tags = ", ".join(finding.get("status_tags") or [])
    text = finding.get("traditional_text") if mode_preference == "traditional" else finding.get("coaching_text")
    lines = [f"### {finding['title']}  `[{tags}]`", f"{text}"]
    supp = finding.get("supporting_factors") or []
    contr = finding.get("contradicting_factors") or []
    if supp:
        lines.append("- **Supporting:** " + "; ".join(supp))
    if contr:
        lines.append("- **Contradicting / qualifiers:** " + "; ".join(contr))
    lines.append(f"- *Source:* {finding.get('source')}")
    return "\n".join(lines)


def write_answer(
    kind: str,
    question: str,
    psychology: dict[str, Any],
    career: dict[str, Any],
    period: dict[str, Any],
    *,
    findings: list[dict[str, Any]] | None = None,
    mode_preference: str = "coaching",
    sensitivity_warnings: list[str] | None = None,
    packet: dict[str, Any] | None = None,
) -> str:
    dasha = period.get("mahadasha") or {}
    antara = period.get("antardasha") or {}
    period_line = f"{dasha.get('lord', 'unknown')} mahadasha"
    if antara.get("lord"):
        period_line += f", {antara['lord']} antardasha"

    sections: list[str] = []

    if packet:
        intents_str = ", ".join(packet.get("intents") or [])
        lagna = packet.get("lagna") or {}
        sections.append(
            f"**Focus detected:** `{intents_str}` · **Lagna:** {lagna.get('sign', '—')} · **Active dasha:** {period_line}"
        )

        # Explicitly asked houses first
        if packet.get("focused_houses"):
            sections.append(
                "## Relevant Houses\n" + "\n".join(_format_house_section(hd) for hd in packet["focused_houses"])
            )

        # Specific planet deep-dives (7-layer evidence!)
        if packet.get("focused_planets"):
            show_count = 3 if ("planet_focus" in (packet.get("intents") or [])) else 2
            sections.append("\n\n".join(_format_planet_section(pd) for pd in packet["focused_planets"][:show_count]))

        # Preserve explicit struggle framing for compensating strength
        if kind == "struggle":
            strengths = psychology.get("strengths") or []
            helper = strengths[0]["planet"] if strengths else "a stronger supporting factor"
            helper_use = strengths[0]["use"] if strengths else "steady practice"
            sections.append(
                f"To answer this struggle, pair the friction above with your **compensating strength** ({helper}: {helper_use}). "
                "Take one small action this week that uses that strength directly where the pressure shows up."
            )

        # Matching classical rules
        if findings:
            sections.append("## Matched Classical Rules\n\n" + "\n\n".join(_format_finding(f, mode_preference) for f in findings[:4]))

        # Optional local classical text excerpts
        if packet.get("rag_hits"):
            rag_lines = [f"- **{h['source']}:** {h['excerpt']}" for h in packet["rag_hits"]]
            sections.append("## Local Classical Text Excerpts\n" + "\n".join(rag_lines))
    else:
        strengths = psychology.get("strengths") or []
        strong_names = ", ".join(row["planet"] for row in strengths) or "the better-supported planets"
        sections.append(f"Current period: **{period_line}**. Usable strengths: {strong_names}.")

    if sensitivity_warnings:
        sections.append("**Birth-time & cusp notes:**\n" + "\n".join(f"- {w}" for w in sensitivity_warnings[:4]))

    sections.append(f"*You asked:* {question.strip()}")
    sections.append(str(psychology.get("disclaimer") or ""))
    return "\n\n".join(s for s in sections if s)
