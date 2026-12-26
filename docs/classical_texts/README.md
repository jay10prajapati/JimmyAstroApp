# Classical Reference Notes (`docs/classical_texts/`)

This directory powers the lightweight heading-aware BM25 retriever in `backend/rag.py` (used by `query_router.py` and the `lookup_classical_text` MCP tool).

## Included Curated Reference Packs (Committed)
These files are original, copyright-safe Parashari summaries aligned with JimmyAstroApp's canon:
- `bphs_dasha_effects.md` — Vimshottari Mahadasha / Antardasha principles & modifiers
- `phaladeepika_gochara_transits.md` — Gochara, Vedha, Sade Sati, Jupiter & Saturn transits
- `laghu_parashari_functional_rules.md` — Functional benefic/malefic, Yogakaraka, and Kendradhipati rules for all 12 Lagnas
- `yoga_cancellations_exceptions.md` — Neecha Bhanga, Kemadruma exceptions, Daridra relief, Raja Yoga magnitude, combustion, wide orbs
- `divisional_charts_guide.md` — Reading checklists for D2, D9, D10, D20, D24, and D27

## Adding Your Own Personal Notes (`local/` — Gitignored)
Place any personal `.md` or `.txt` study notes (including notes from copyrighted books you own) inside `docs/classical_texts/local/`. That folder is `.gitignore`d so it will **never** be committed or pushed to GitHub.

### Formatting Tip for Best BM25 Retrieval
- Use clear `##` / `###` headings (`## Leo Lagna`, `## Sade Sati`, `## Kemadruma Exception`). Heading tokens carry **2× weight** in ranking.
- Keep each section focused on one concept (2–6 sentences).
- `README.md` is automatically skipped by the indexer.
