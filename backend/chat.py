"""Hybrid chart-grounded chat using Question Router + Targeted Evidence Packet + 3-round MCP tool-calling."""
from __future__ import annotations

import json
import logging
import os
from typing import Any

import httpx

logger = logging.getLogger(__name__)

from .glossary import GLOSSARY
from .grounded import classify, write_answer
from .query_router import build_evidence_packet
from .tools import call_tool, chat_tool_schemas

MAX_TOOL_ROUNDS = 3

SYSTEM_PROMPT = """You are JimmyAstroApp, a Classical Parashari Jyotish interpreter and grounded coach.
Rules:
1. You have a budget of up to 3 tool rounds. Use parallel tool calls when you need multiple facts (e.g., get_varga_chart for D9, get_dasha_timeline for timing, get_transits_at for a future date, get_planet_analysis, get_house_analysis, get_varshaphal, get_ashtakavarga, get_yoga_details).
2. Birth details and calculation settings are auto-injected by the server — pass only clean tool parameters (e.g., {"house": 7}, {"varga": "D9"}, {"date": "2027-06-01"}).
3. Never invent planets, degrees, dashas, transits, or yogas. Ground every major claim in computed tool outputs.
4. Honour explicit status tags (converging, mixed, conflicting, cancelled, pending_tie, time_sensitive). Show supporting vs. contradicting factors when evidence is mixed or conflicting.
5. Use transliterated Sanskrit terms accurately (Lagna, Navamsa, Shadbala, Sade Sati, etc.) with brief plain-English phrasing.
6. No fear language, no clinical diagnosis, no guaranteed event predictions.
7. Write clean Markdown with short headings and bullet lists. Do not mention internal tool names like get_synthesis_ledger.
"""


def _openai_tool_defs() -> list[dict[str, Any]]:
    return [
        {
            "type": "function",
            "function": {
                "name": schema["name"],
                "description": schema["description"],
                "parameters": schema["inputSchema"],
            },
        }
        for schema in chat_tool_schemas()
    ]


def _collect_glossary_hits(text: str) -> list[dict[str, str]]:
    lower = text.lower()
    hits = []
    for term, definition in GLOSSARY.items():
        if term.lower() in lower:
            hits.append({"term": term, "definition": definition})
    return hits[:12]


def _tool_bundle(birth: dict[str, Any], settings: dict[str, Any] | None, message: str) -> dict[str, Any]:
    ledger = call_tool("get_synthesis_ledger", birth, settings)
    packet = build_evidence_packet(message, ledger)
    psychology = call_tool("get_psychology_pack", birth, settings)
    career = call_tool("get_career_pack", birth, settings)
    period = call_tool("get_current_period", birth, settings)
    legacy_kind = classify(message)
    kind = "struggle" if legacy_kind == "struggle" else packet["kind"]

    used = ["get_synthesis_ledger", "get_profile_chart", "get_psychology_pack", "get_career_pack", "get_current_period"]
    bundle: dict[str, Any] = {
        "kind": kind,
        "domains": packet["domains"],
        "packet": packet,
        "psychology": psychology,
        "career": career,
        "period": period,
        "findings": packet["findings"],
        "confirmation": packet["confirmation"],
        "sensitivity_warnings": packet["sensitivity_warnings"],
        "tools_used": used,
    }
    if kind == "struggle":
        bundle["strengths"] = call_tool("get_strengths", birth, settings)
        used.append("get_strengths")
    return bundle


def _model_answer(
    message: str,
    history: list[dict[str, str]],
    birth: dict[str, Any],
    settings: dict[str, Any] | None,
    bundle: dict[str, Any],
    mode_preference: str,
    max_rounds: int = MAX_TOOL_ROUNDS,
) -> tuple[str | None, list[str], list[dict[str, Any]], str | None]:
    key = os.getenv("JIMMY_AI_API_KEY") or os.getenv("OPENAI_API_KEY")
    if not key:
        return None, [], [], "No AI API key configured (set JIMMY_AI_API_KEY in .env and restart the backend)."
    base = os.getenv("JIMMY_AI_BASE_URL", "https://api.openai.com/v1").rstrip("/")
    model = os.getenv("JIMMY_AI_MODEL", "gpt-4o-mini")

    extra_tools: list[str] = []
    tool_trace: list[dict[str, Any]] = []
    messages: list[dict[str, Any]] = [
        {"role": "system", "content": SYSTEM_PROMPT + f"\nPreferred tone: {mode_preference}."}
    ]
    for item in history[-8:]:
        if item.get("role") in ("user", "assistant") and item.get("content"):
            messages.append({"role": item["role"], "content": item["content"]})

    messages.append({
        "role": "user",
        "content": (
            f"Question: {message}\n\n"
            "Targeted Evidence Packet (pre-computed from 7-layer Synthesis Ledger; call tools if you need "
            "more vargas, future transits, dasha timeline, Varshaphal, Ashtakavarga, or specific planet/house details):\n"
            f"{json.dumps(bundle['packet'], default=str)[:24000]}"
        ),
    })

    headers = {"Authorization": f"Bearer {key}", "Content-Type": "application/json"}
    tool_defs = _openai_tool_defs()
    rounds = max(1, min(MAX_TOOL_ROUNDS, int(max_rounds)))

    try:
        use_tools = True
        for round_idx in range(1, rounds + 1):
            payload: dict[str, Any] = {
                "model": model,
                "messages": messages,
                "temperature": 0.35,
            }
            if use_tools:
                payload["tools"] = tool_defs
                payload["tool_choice"] = "auto"

            response = httpx.post(f"{base}/chat/completions", headers=headers, json=payload, timeout=60)
            if use_tools and round_idx == 1 and response.status_code in (400, 422):
                logger.warning("Provider rejected tool definitions (%s); retrying without tools.", response.status_code)
                use_tools = False
                payload.pop("tools", None)
                payload.pop("tool_choice", None)
                response = httpx.post(f"{base}/chat/completions", headers=headers, json=payload, timeout=60)
            response.raise_for_status()

            choice = response.json()["choices"][0]["message"]
            tool_calls = choice.get("tool_calls") or []
            if not tool_calls:
                content = choice.get("content")
                if content:
                    return content, extra_tools, tool_trace, None
                return None, extra_tools, tool_trace, f"Model '{model}' returned an empty reply."

            messages.append(choice)
            for tc in tool_calls:
                fn_name = tc["function"]["name"]
                try:
                    raw_args = json.loads(tc["function"].get("arguments") or "{}")
                except json.JSONDecodeError:
                    raw_args = {}
                safe_args = {k: v for k, v in raw_args.items() if k not in ("birth", "settings")}
                try:
                    result = call_tool(fn_name, birth, settings, **safe_args)
                    extra_tools.append(fn_name)
                    tool_trace.append({"round": round_idx, "tool": fn_name, "args": safe_args, "ok": True})
                except Exception as exc:
                    result = {"error": str(exc)}
                    tool_trace.append({"round": round_idx, "tool": fn_name, "args": safe_args, "ok": False, "error": str(exc)})
                messages.append({
                    "role": "tool",
                    "tool_call_id": tc["id"],
                    "content": json.dumps(result, default=str)[:12000],
                })

        # Final forced synthesis after max_rounds: never discard gathered tool evidence!
        messages.append({
            "role": "user",
            "content": "You have reached the tool-calling limit. Provide your final, complete, well-structured Markdown answer using all evidence gathered above.",
        })
        final_payload: dict[str, Any] = {
            "model": model,
            "messages": messages,
            "temperature": 0.35,
            "tool_choice": "none",
        }
        final_resp = httpx.post(f"{base}/chat/completions", headers=headers, json=final_payload, timeout=60)
        if final_resp.status_code in (400, 422):
            final_payload.pop("tool_choice", None)
            final_resp = httpx.post(f"{base}/chat/completions", headers=headers, json=final_payload, timeout=60)
        final_resp.raise_for_status()
        final_content = final_resp.json()["choices"][0]["message"].get("content")
        if final_content:
            return final_content, extra_tools, tool_trace, None
        return None, extra_tools, tool_trace, f"Model '{model}' returned an empty final synthesis."
    except httpx.HTTPStatusError as exc:
        err = f"AI HTTP {exc.response.status_code} from {model}: {exc.response.text[:200]}"
        logger.warning(err)
        return None, extra_tools, tool_trace, err
    except Exception as exc:
        err = f"AI request failed ({type(exc).__name__}): {exc}"
        logger.warning(err)
        return None, extra_tools, tool_trace, err


def answer_chat(
    birth: dict[str, Any],
    message: str,
    settings: dict[str, Any] | None = None,
    history: list[dict[str, str]] | None = None,
    use_ai: bool = False,
    mode_preference: str = "coaching",
) -> dict[str, Any]:
    if not birth:
        raise ValueError("A birth profile is required before chart chat can answer.")
    if not (message or "").strip():
        raise ValueError("A question is required.")
    if mode_preference not in ("coaching", "traditional"):
        mode_preference = "coaching"

    bundle = _tool_bundle(birth, settings, message)
    packet = bundle["packet"]
    if use_ai:
        model_text, extra_tools, tool_trace, ai_error = _model_answer(
            message, history or [], birth, settings, bundle, mode_preference
        )
    else:
        model_text, extra_tools, tool_trace, ai_error = None, [], [], None

    grounded = write_answer(
        bundle["kind"],
        message,
        bundle["psychology"],
        bundle["career"],
        bundle["period"],
        findings=bundle["findings"],
        mode_preference=mode_preference,
        sensitivity_warnings=bundle["sensitivity_warnings"],
        packet=packet,
    )
    final_answer = model_text or grounded
    citations = (bundle["psychology"].get("citations") or []) + (bundle["career"].get("citations") or [])
    tools_used = list(dict.fromkeys(bundle["tools_used"] + extra_tools))

    analysis_summary = {
        "intents": packet["intents"],
        "entities": packet["entities"],
        "domains": packet["domains"],
        "focused_planets": [p["planet"] for p in packet["focused_planets"]],
        "focused_houses": [h["house"] for h in packet["focused_houses"]],
        "rag_hit_count": len(packet.get("rag_hits") or []),
        "timing": packet["timing"],
        "ai_packet_chars": len(json.dumps(packet, default=str)),
        "tool_rounds_used": max((t["round"] for t in tool_trace), default=0),
        "max_tool_rounds": MAX_TOOL_ROUNDS,
        "tool_trace": tool_trace,
    }

    return {
        "answer": final_answer,
        "mode": "model" if model_text else "grounded",
        "ai_requested": bool(use_ai),
        "ai_error": ai_error,
        "mode_preference": mode_preference,
        "kind": bundle["kind"],
        "tools_used": tools_used,
        "findings": bundle["findings"],
        "analysis": analysis_summary,
        "sensitivity_warnings": bundle["sensitivity_warnings"],
        "glossary_terms": _collect_glossary_hits(final_answer),
        "citations": citations,
        "disclaimer": bundle["psychology"].get("disclaimer"),
    }
