"""Grounded chat: always compute chart tools first, then answer."""
from __future__ import annotations

import json
import os
from typing import Any

import httpx

from .grounded import classify, write_answer
from .tools import call_tool

SYSTEM_PROMPT = """You are JimmyAstroApp, a chart-grounded coach.
Use only the supplied tool results. Do not invent planet positions, dashas, or yogas.
Speak as self-reflection and practical next steps. No fear language, no diagnosis, no guaranteed events.
Cite the computed factors behind major claims. If indications conflict, say so.
If birth time is uncertain, avoid overconfident divisional-chart claims.
Write the reply in Markdown: short headings, bold for key placements, and bullet or numbered lists where they help.
Do not mention internal tool names such as get_profile_chart.
"""


def _tool_bundle(birth: dict[str, Any], settings: dict[str, Any] | None, message: str) -> dict[str, Any]:
    kind = classify(message)
    used = ["get_profile_chart", "get_psychology_pack", "get_current_period"]
    bundle = {
        "kind": kind,
        "chart": call_tool("get_profile_chart", birth, settings),
        "psychology": call_tool("get_psychology_pack", birth, settings),
        "period": call_tool("get_current_period", birth, settings),
    }
    if kind in ("career", "goal"):
        bundle["career"] = call_tool("get_career_pack", birth, settings)
        used.append("get_career_pack")
    else:
        bundle["career"] = call_tool("get_career_pack", birth, settings)
        used.append("get_career_pack")
    if kind == "struggle":
        bundle["strengths"] = call_tool("get_strengths", birth, settings)
        used.append("get_strengths")
    bundle["tools_used"] = used
    return bundle


def _model_answer(message: str, history: list[dict[str, str]], bundle: dict[str, Any]) -> str | None:
    key = os.getenv("JIMMY_AI_API_KEY") or os.getenv("OPENAI_API_KEY")
    if not key:
        return None
    base = os.getenv("JIMMY_AI_BASE_URL", "https://api.openai.com/v1").rstrip("/")
    model = os.getenv("JIMMY_AI_MODEL", "gpt-4o-mini")
    messages = [{"role": "system", "content": SYSTEM_PROMPT}]
    for item in history[-8:]:
        if item.get("role") in ("user", "assistant") and item.get("content"):
            messages.append({"role": item["role"], "content": item["content"]})
    messages.append({
        "role": "user",
        "content": (
            f"Question: {message}\n\nComputed evidence (do not invent beyond this):\n"
            f"{json.dumps(bundle, default=str)[:24000]}"
        ),
    })
    try:
        response = httpx.post(
            f"{base}/chat/completions",
            headers={"Authorization": f"Bearer {key}", "Content-Type": "application/json"},
            json={"model": model, "messages": messages, "temperature": 0.4},
            timeout=60,
        )
        response.raise_for_status()
        return response.json()["choices"][0]["message"]["content"]
    except Exception:
        return None


def answer_chat(
    birth: dict[str, Any],
    message: str,
    settings: dict[str, Any] | None = None,
    history: list[dict[str, str]] | None = None,
    use_ai: bool = False,
) -> dict[str, Any]:
    if not birth:
        raise ValueError("A birth profile is required before chart chat can answer.")
    if not (message or "").strip():
        raise ValueError("A question is required.")
    bundle = _tool_bundle(birth, settings, message)
    model_text = _model_answer(message, history or [], bundle) if use_ai else None
    grounded = write_answer(bundle["kind"], message, bundle["psychology"], bundle["career"], bundle["period"])
    citations = (bundle["psychology"].get("citations") or []) + (bundle["career"].get("citations") or [])
    return {
        "answer": model_text or grounded,
        "mode": "model" if model_text else "grounded",
        "kind": bundle["kind"],
        "tools_used": bundle["tools_used"],
        "citations": citations,
        "disclaimer": bundle["psychology"].get("disclaimer"),
    }
