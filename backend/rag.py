"""Lightweight heading-aware BM25 retrieval over local classical reference notes.

Reads Markdown (.md) and plain-text (.txt) files recursively from
docs/classical_texts/ (including the gitignored docs/classical_texts/local/
folder for personal copyrighted notes). Zero external ML dependencies.
SPDX-License-Identifier: AGPL-3.0-or-later
"""
from __future__ import annotations

import math
import re
from collections import Counter
from dataclasses import dataclass
from pathlib import Path
from typing import Any

TEXTS_DIR = Path(__file__).resolve().parents[1] / "docs" / "classical_texts"

_STOP_WORDS = {
    "what", "when", "where", "which", "with", "that", "this", "about", "from",
    "have", "will", "your", "chart", "does", "into", "their", "them", "they",
    "then", "than", "more", "some", "such", "also", "been", "being", "were",
    "would", "could", "should", "there", "here", "tell", "give", "show", "read",
    "house", "houses", "planet", "planets", "sign", "signs",
}

_BM25_K1 = 1.5
_BM25_B = 0.75
_HEADING_RE = re.compile(r"^(#{1,4})\s+(.+?)\s*$")
_WORD_RE = re.compile(r"[a-zA-Z0-9]{2,}")


@dataclass(frozen=True)
class _Chunk:
    source: str
    heading: str
    text: str
    tokens: tuple[str, ...]
    tf: Counter[str]
    length: int


def _stem(word: str) -> str:
    w = word.lower()
    for suffix in ("ings", "ing", "tion", "ions", "ment", "ness", "ied", "ies", "ed", "es", "s"):
        if len(w) > len(suffix) + 3 and w.endswith(suffix):
            if suffix == "ies":
                return w[:-3] + "y"
            if suffix == "ied":
                return w[:-3] + "y"
            return w[: -len(suffix)]
    return w


def _tokenize(text: str, *, filter_stops: bool = True) -> list[str]:
    out: list[str] = []
    for raw in _WORD_RE.findall(text.lower()):
        if filter_stops and raw in _STOP_WORDS:
            continue
        out.append(_stem(raw))
    return out


def _chunk_markdown(source: str, content: str) -> list[_Chunk]:
    chunks: list[_Chunk] = []
    heading_stack: list[tuple[int, str]] = []
    buf: list[str] = []

    def flush() -> None:
        body = "\n".join(buf).strip()
        buf.clear()
        if len(body) < 30:
            return
        heading = " > ".join(title for _, title in heading_stack) or Path(source).stem
        heading_tokens = _tokenize(heading, filter_stops=False)
        body_tokens = _tokenize(body, filter_stops=True)
        # Weight section headings 2x so exact topic/Lagna/yoga sections rank first.
        combined = heading_tokens * 2 + body_tokens
        if not combined:
            return
        chunks.append(_Chunk(
            source=source,
            heading=heading,
            text=body[:700],
            tokens=tuple(combined),
            tf=Counter(combined),
            length=len(combined),
        ))

    for line in content.splitlines():
        m = _HEADING_RE.match(line.strip())
        if m:
            flush()
            level = len(m.group(1))
            title = m.group(2).strip()
            heading_stack = [(lv, t) for lv, t in heading_stack if lv < level]
            heading_stack.append((level, title))
            continue
        if not line.strip():
            # Split long sections on blank lines while preserving the heading context.
            if sum(len(x) for x in buf) >= 180:
                flush()
            else:
                buf.append("")
            continue
        buf.append(line)
    flush()
    return chunks


def _load_chunks(texts_dir: Path | None = None) -> list[_Chunk]:
    root = texts_dir or TEXTS_DIR
    if not root.exists():
        return []
    chunks: list[_Chunk] = []
    for path in sorted(root.rglob("*")):
        if not path.is_file() or path.suffix.lower() not in (".md", ".txt"):
            continue
        if path.name.lower() == "readme.md":
            continue
        try:
            content = path.read_text(encoding="utf-8", errors="ignore")
        except OSError:
            continue
        rel = str(path.relative_to(root))
        chunks.extend(_chunk_markdown(rel, content))
    return chunks


def search_classical_texts(
    query: str,
    max_hits: int = 3,
    texts_dir: Path | None = None,
) -> list[dict[str, Any]]:
    q_tokens = _tokenize(query, filter_stops=True)
    if not q_tokens:
        q_tokens = _tokenize(query, filter_stops=False)
    if not q_tokens:
        return []

    chunks = _load_chunks(texts_dir)
    if not chunks:
        return []

    n_docs = len(chunks)
    avg_dl = sum(ch.length for ch in chunks) / n_docs
    unique_q = set(q_tokens)
    doc_freq = {tok: sum(1 for ch in chunks if tok in ch.tf) for tok in unique_q}

    scored: list[tuple[float, _Chunk]] = []
    for ch in chunks:
        score = 0.0
        for tok in unique_q:
            tf = ch.tf.get(tok, 0)
            if tf == 0:
                continue
            df = doc_freq[tok]
            idf = math.log(1.0 + (n_docs - df + 0.5) / (df + 0.5))
            denom = tf + _BM25_K1 * (1.0 - _BM25_B + _BM25_B * (ch.length / avg_dl))
            score += idf * (tf * (_BM25_K1 + 1.0)) / denom
        if score > 0.0:
            scored.append((score, ch))

    scored.sort(key=lambda item: item[0], reverse=True)
    return [
        {
            "source": ch.source,
            "heading": ch.heading,
            "score": round(score, 3),
            "excerpt": ch.text,
        }
        for score, ch in scored[:max_hits]
    ]
