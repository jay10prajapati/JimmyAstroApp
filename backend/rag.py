"""Optional local RAG hook for user-supplied classical texts.

Place Markdown (.md) or plain-text (.txt) excerpts under docs/classical_texts/.
When the directory is empty, search_classical_texts() cleanly returns [].
SPDX-License-Identifier: AGPL-3.0-or-later
"""
from __future__ import annotations

import re
from pathlib import Path
from typing import Any

TEXTS_DIR = Path(__file__).resolve().parents[1] / "docs" / "classical_texts"


def search_classical_texts(query: str, max_hits: int = 3) -> list[dict[str, Any]]:
    if not TEXTS_DIR.exists():
        return []
    tokens = {t for t in re.findall(r"[a-zA-Z]{3,}", query.lower()) if t not in {"what", "when", "with", "that", "this", "about", "from", "have", "will", "your", "chart"}}
    if not tokens:
        return []
    hits: list[dict[str, Any]] = []
    for path in sorted(TEXTS_DIR.rglob("*")):
        if not path.is_file() or path.suffix.lower() not in (".md", ".txt"):
            continue
        try:
            text = path.read_text(encoding="utf-8", errors="ignore")
        except OSError:
            continue
        for para in text.split("\n\n"):
            snippet = para.strip()
            if len(snippet) < 30:
                continue
            lower = snippet.lower()
            score = sum(1 for tok in tokens if tok in lower)
            if score > 0:
                hits.append({
                    "source": str(path.relative_to(TEXTS_DIR)),
                    "score": score,
                    "excerpt": snippet[:500],
                })
    hits.sort(key=lambda row: row["score"], reverse=True)
    return hits[:max_hits]
