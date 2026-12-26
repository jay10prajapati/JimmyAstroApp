"""Minimal MCP stdio server wrapping the same chart tools as in-app chat.

The caller must supply birth details. This server does not read another
person's stored browser profile.
"""
from __future__ import annotations

import json
import sys
from typing import Any

from backend.tools import TOOL_SCHEMAS, call_tool

PROTOCOL = "2024-11-05"


def _read() -> dict[str, Any] | None:
    headers: dict[str, str] = {}
    while True:
        line = sys.stdin.buffer.readline()
        if not line:
            return None
        if line in (b"\r\n", b"\n"):
            break
        key, _, value = line.decode("utf-8").partition(":")
        headers[key.strip().lower()] = value.strip()
    length = int(headers.get("content-length") or 0)
    if length <= 0:
        return None
    payload = sys.stdin.buffer.read(length)
    return json.loads(payload.decode("utf-8"))


def _write(message: dict[str, Any]) -> None:
    raw = json.dumps(message).encode("utf-8")
    sys.stdout.buffer.write(f"Content-Length: {len(raw)}\r\n\r\n".encode("ascii") + raw)
    sys.stdout.buffer.flush()


def _result(id_: Any, result: Any) -> None:
    _write({"jsonrpc": "2.0", "id": id_, "result": result})


def _error(id_: Any, code: int, message: str) -> None:
    _write({"jsonrpc": "2.0", "id": id_, "error": {"code": code, "message": message}})


def handle(message: dict[str, Any]) -> None:
    method = message.get("method")
    id_ = message.get("id")
    params = message.get("params") or {}
    if method == "initialize":
        _result(id_, {
            "protocolVersion": PROTOCOL,
            "capabilities": {"tools": {}},
            "serverInfo": {"name": "jimmy-astro-app", "version": "0.1.0"},
        })
        return
    if method == "notifications/initialized":
        return
    if method == "tools/list":
        _result(id_, {"tools": TOOL_SCHEMAS})
        return
    if method == "tools/call":
        name = params.get("name")
        args = params.get("arguments") or {}
        birth = args.get("birth")
        if not birth and name not in ("get_glossary", "lookup_classical_text"):
            _error(id_, -32602, "birth details are required; do not guess a chart")
            return
        try:
            call_kwargs = {k: v for k, v in args.items() if k not in ("birth", "settings")}
            data = call_tool(name, birth, args.get("settings"), **call_kwargs)
        except Exception as exc:
            _error(id_, -32000, str(exc))
            return
        _result(id_, {"content": [{"type": "text", "text": json.dumps(data, default=str)}]})
        return
    if method == "ping":
        _result(id_, {})
        return
    if id_ is not None:
        _error(id_, -32601, f"Unknown method: {method}")


def main() -> None:
    while True:
        message = _read()
        if message is None:
            break
        handle(message)


if __name__ == "__main__":
    main()
