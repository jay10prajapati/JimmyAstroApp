"""Export single-source-of-truth rules, lookup tables, glossary, and curated .md packs to web.

Strictly excludes docs/classical_texts/local/ and README.md so personal notes
are never bundled into the public GitHub Pages build.
SPDX-License-Identifier: AGPL-3.0-or-later
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))

from backend.glossary import GLOSSARY
from backend.knowledge.lords_houses import HOUSE_DOMAIN, TARGET_EFFECT
from backend.knowledge.nakshatras import NAKSHATRA_PROFILES, _ALIASES as NAKSHATRA_ALIASES
from backend.knowledge.planets_houses import PLANET_HOUSE_DATA

PACKS_DIR = ROOT / "backend" / "rules" / "packs"
TEXTS_DIR = ROOT / "docs" / "classical_texts"
OUT_FILE = ROOT / "web" / "src" / "guidance" / "generated" / "knowledge.json"


def main() -> None:
    packs: dict[str, list[dict]] = {}
    for path in sorted(PACKS_DIR.glob("*.json")):
        payload = json.loads(path.read_text(encoding="utf-8"))
        packs[path.stem] = payload.get("rules") if isinstance(payload, dict) else payload

    docs: list[dict[str, str]] = []
    for path in sorted(TEXTS_DIR.rglob("*")):
        if not path.is_file() or path.suffix.lower() not in (".md", ".txt"):
            continue
        rel = path.relative_to(TEXTS_DIR)
        if "local" in rel.parts or path.name.lower() == "readme.md":
            continue
        docs.append({
            "source": str(rel).replace("\\", "/"),
            "content": path.read_text(encoding="utf-8"),
        })

    bundle = {
        "packs": packs,
        "docs": docs,
        "glossary": GLOSSARY,
        "planetHouse": PLANET_HOUSE_DATA,
        "houseDomain": {str(k): v for k, v in HOUSE_DOMAIN.items()},
        "targetEffect": {str(k): v for k, v in TARGET_EFFECT.items()},
        "nakshatras": NAKSHATRA_PROFILES,
        "nakshatraAliases": NAKSHATRA_ALIASES,
    }
    OUT_FILE.parent.mkdir(parents=True, exist_ok=True)
    OUT_FILE.write_text(json.dumps(bundle, ensure_ascii=False), encoding="utf-8")
    print(f"Wrote {OUT_FILE} ({OUT_FILE.stat().st_size} bytes, {sum(len(v) for v in packs.values())} rules, {len(docs)} .md docs)")


if __name__ == "__main__":
    main()
