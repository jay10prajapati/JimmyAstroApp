"""Dataclass schema for modular JSON rule packs and evaluated findings.

SPDX-License-Identifier: AGPL-3.0-or-later
"""
from __future__ import annotations

from dataclasses import asdict, dataclass, field
from typing import Any

VALID_DOMAINS = ("core", "mind", "career", "timing", "relationships", "wealth_dharma")
VALID_TAGS = ("converging", "mixed", "conflicting", "cancelled", "pending_tie", "time_sensitive")


@dataclass(frozen=True)
class RuleDefinition:
    id: str
    domain: str
    title: str
    condition: dict[str, Any]
    traditional_text: str
    coaching_text: str
    source: str
    depends_on_varga: list[str] = field(default_factory=list)
    strength_modifiers: list[dict[str, Any]] = field(default_factory=list)
    exceptions_or_conflicts: list[dict[str, Any]] = field(default_factory=list)
    polarity: str = "neutral"  # supportive | challenging | neutral

    @classmethod
    def from_dict(cls, raw: dict[str, Any]) -> "RuleDefinition":
        domain = str(raw["domain"])
        if domain not in VALID_DOMAINS:
            raise ValueError(f"Invalid rule domain '{domain}' in rule {raw.get('id')}")
        for required in ("id", "title", "condition", "traditional_text", "coaching_text", "source"):
            if not raw.get(required):
                raise ValueError(f"Rule missing required field '{required}': {raw}")
        return cls(
            id=str(raw["id"]),
            domain=domain,
            title=str(raw["title"]),
            condition=dict(raw["condition"]),
            traditional_text=str(raw["traditional_text"]),
            coaching_text=str(raw["coaching_text"]),
            source=str(raw["source"]),
            depends_on_varga=list(raw.get("depends_on_varga") or []),
            strength_modifiers=list(raw.get("strength_modifiers") or []),
            exceptions_or_conflicts=list(raw.get("exceptions_or_conflicts") or []),
            polarity=str(raw.get("polarity") or "neutral"),
        )


@dataclass
class RuleFinding:
    rule_id: str
    domain: str
    title: str
    polarity: str
    traditional_text: str
    coaching_text: str
    source: str
    status_tags: list[str]
    supporting_factors: list[str]
    contradicting_factors: list[str]
    depends_on_varga: list[str]

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)
