# JimmyAstroApp — idea, plan, and current state

Use this page as the starting point for later discussion. Setup commands stay in [README.md](README.md).

## Idea

Keep a trusted Vedic calculation app, then add a chat layer so a person can talk about mind patterns, career, goals, struggles, and what is already working. Answers must come from **that person’s computed chart**, not generic sun-sign text.

This is self-reflection coaching. It is not a clinical psychology test, not a diagnosis, and not a guaranteed prediction.

## Names and license

- Product, folder, and intended GitHub repo: **JimmyAstroApp**
- Local path: `/Users/jay/My Local Storage/MyAppProjects/JimmyAstroApp`
- npm: `jimmy-astro-app` · Python: `jimmy_astro_app` · MCP id: `jimmy-astro-app`
- License: AGPL-3.0-or-later, plus upstream NOTICE terms
- Keep Chethan attribution. Mark this as a modified product.
- Do not use **Jyotish Daily** or **Vedic Astrology Toolkit** as this product’s name.

## Source we kept

The calculation UI is the web app from [chethandvg/vedic-astrology-toolkit](https://github.com/chethandvg/vedic-astrology-toolkit).

Kept screens:

- Landing, profiles, new profile, settings, about
- Today, Week, Month, Year
- Chart: North/South drawings, vargas, planets, panchanga, dasha, yogas, strengths
- Varshaphal / annual chart
- Kundli matching
- Printable report
- Languages: English, Kannada, Hindi, Tamil, Telugu
- Settings: ayanamsa, nodes, dasha year model
- Offline/PWA behavior for the calculation screens

Browser calculations still run locally with Swiss Ephemeris WASM. Birth profiles stay in `localStorage`.

## What we added

1. **Dual-mode Guidance Report** at `/p/:id/guidance` with Traditional Jyotish and Self-Reflection Coaching views across 6 domains (`core`, `mind`, `career`, `timing`, `relationships`, `wealth_dharma`), 3-frame confirmation (`D1 Lagna + Chandra Lagna + Topical Varga`), status badges, and snapshot/JSON export.
2. **Chat screen** at `/p/:id/chat` with `localStorage` history, per-message mode badges (**`AI · model`**, **`Grounded · AI fallback`**, **`Grounded · no AI`**), visible `ai_error` callout on fallback, collapsible **Evidence & Conflicts** drawer, **Sanskrit Glossary**, and **What was analyzed** inspector (showing intents, planets/houses inspected, packet size, RAG hits, and `R1–R3` MCP tool trace).
3. **7-Layer Chart Synthesis Ledger** (`backend/synthesis.py`) assembling placement/±5m stability + Bhava Chalit cusp warnings, lordship/functional role/Badhaka/Maraka, dignity/combustion/avasthas/Shadbala/Vimsopaka/Ashtakavarga, interactions (conjunctions, Graha & Rasi aspects, Parivartana, Argala, dispositor chains), yogas & exceptions (`pending_mercury_nature` preserved), 3-frame confirmation, and timing activation.
4. **Unified promise model** (`backend/promise.py`) ported from `web/src/engine/promise.ts` so UI forecasts, Report, Chat, and MCP share the exact same functional nature, Vipareeta, upachaya, and `chain_promise` logic.
5. **Modular Parashari rule packs** (`backend/rules/packs/*.json` + `evaluator.py`) with 31 cited rules carrying `traditional_text`, `coaching_text`, `source`, `strength_modifiers`, and `exceptions_or_conflicts` — tagged explicitly as `converging`, `mixed`, `conflicting`, `cancelled`, `pending_tie`, or `time_sensitive`.
6. **Classical lookup tables & optional local RAG hook**: 9×12 = **108 planet-in-house** (`planets_houses.py`), 12×12 = **144 house-lord-in-house** (`lords_houses.py`), **27 Nakshatra profiles** (`nakshatras.py`), and `backend/rag.py` over `docs/classical_texts/`.
7. **Question Router & Targeted Evidence Packet** (`backend/query_router.py`) detecting intents (with synonyms/stems) and extracting planets (incl. Sanskrit aliases like `Shani`, `Guru`, `Mangal`, `Shukra`), houses (1–12), signs, nakshatras, vargas, and met yogas before answering in both non-AI and AI modes.
8. **22 shared typed tools & MCP stdio server** (`backend/tools.py`, `mcp_server/server.py`) with auto-injected `birth`/`settings` for in-app Chat and explicit `birth` for external MCP callers.
9. **3-round OpenAI-compatible AI tool-calling** (`backend/chat.py`, `MAX_TOOL_ROUNDS = 3`) with parallel calls per round, retry without tools on HTTP `400`/`422`, and a final forced synthesis call (`tool_choice: "none"`) so gathered evidence is never discarded.
10. **Full 6-ayanamsa parity** between browser WASM and Python (`lahiri`, `raman`, `krishnamurti`, `true_citra`, `true_pushya`, `yukteshwar`).

## Architecture

```text
Calculation screens   →  browser WASM engine      →  localStorage profile
Guidance Report       →  local FastAPI (/api)     →  7-layer Ledger + 6 rule packs
Chat screen           →  local FastAPI (/api)     →  Question Router + Evidence Packet
                                                  →  optional AI (max 3 tool rounds + forced synthesis)
                                                  →  grounded packet writer (non-AI / fallback)
External AI agent     →  MCP stdio server         →  same 22 typed tools (explicit birth required)
```

Chat always computes verified chart evidence first. The model, if enabled, is an interpreter, not a calculator.

## Shared tools (22 total)

Core & synthesis tools:
- `get_profile_chart`, `get_strengths`, `get_yogas`, `get_natal_promise`
- `get_current_period`, `get_timing_context`, `check_birth_time_sensitivity`
- `get_psychology_pack`, `get_career_pack`
- `get_synthesis_ledger`, `get_dual_mode_report`, `get_glossary`

Fine-grained predictive & entity tools:
- `get_planet_analysis(planet)` — 7-layer detail + classical 108/144/nakshatra notes
- `get_house_analysis(house)` — occupants, SAV bindus, lord profile, BPHS ch. 24 note
- `get_varga_chart(varga)` — any of the 20 divisional charts (`D1`–`D60`)
- `get_dasha_timeline(years_ahead, from_date)` — upcoming Vimshottari MD/AD periods
- `get_transits_at(date, varga)` — Gochara transits for any past/future date
- `get_varshaphal(completed_years, year)` — Tajaka annual solar return
- `get_ashtakavarga(varga)` — BAV & SAV tables by sign and house
- `get_yoga_details(name, category)` — yoga hits + `yoga_review` exceptions
- `lookup_classical_text(query)` — searches optional local `docs/classical_texts/`
- `match_profiles(birth, birth_b)` — Ashta Koota (36-point) Kundli matching

Rules for answers:

1. If the question depends on this person, compute chart evidence first.
2. Do not invent placements, degrees, dashas, transits, or yogas.
3. Use the open profile’s calculation settings.
4. Cite computed factors and classical sources behind major claims.
5. Surface conflicting indications, cancellations, pending ties, and ±5 min sensitivity explicitly.
6. If the profile is missing, ask for it.

## Accuracy layers

1. **Chart math:** WASM UI and Python toolkit (full 6-ayanamsa parity: Lahiri, Raman, Krishnamurti, True Citra, True Pushya, Yukteshwar).
2. **Birth data:** date, time, timezone, place, calculation settings, and ±5 min birth-time sensitivity flags.
3. **7-Layer Chart Synthesis Ledger:** deterministic pre-interpretation checks (placement, lordship/functional role, dignity/strength, interactions, yogas & exceptions, 3-frame D1/Moon/Varga confirmation, timing activation). See [INTERPRETATION_PIPELINE.md](INTERPRETATION_PIPELINE.md) and [docs/upstream/](docs/upstream/).
4. **Dual-mode interpretation:** Traditional Parashari Jyotish report + grounded self-reflection coaching chat with explicit tags (`converging`, `mixed`, `conflicting`, `cancelled`, `pending_tie`, `time_sensitive`).

## Privacy

- Calculation screens keep birth details in the browser.
- Chat and Guidance Report send the open profile’s birth details to the **local**, stateless Python API so it can compute the chart and 7-layer ledger.
- No account or backend database is required.
- Chat history and saved reading snapshots stay in browser `localStorage` (with JSON export/import).
- MCP callers must supply birth details. The server does not silently read someone else’s stored profile.

## Implementation map

| Area | Location |
| --- | --- |
| Calculation UI | `web/` |
| Guidance Report page | `web/src/pages/GuidanceReportPage.tsx` |
| Chat page | `web/src/pages/ChatPage.tsx` |
| Chat/snapshot localStorage | `web/src/state/chatStore.ts` |
| Trust badges & glossary UI | `web/src/ui/chat/TrustBadges.tsx`, `web/src/ui/chat/GlossaryTerm.tsx` |
| Chat & Report API | `backend/app.py`, `backend/chat.py` |
| Question Router & Packet | `backend/query_router.py` |
| Unified promise model | `backend/promise.py` (parity port of `web/src/engine/promise.ts`) |
| 7-layer Synthesis Ledger | `backend/synthesis.py` |
| Rule schema, evaluator & packs | `backend/rules/schema.py`, `backend/rules/evaluator.py`, `backend/rules/packs/*.json` |
| Classical lookup tables | `backend/knowledge/planets_houses.py`, `backend/knowledge/lords_houses.py`, `backend/knowledge/nakshatras.py` |
| Optional local RAG hook | `backend/rag.py`, `docs/classical_texts/` |
| Ashta Koota matching | `backend/matching.py` |
| Sanskrit glossary | `backend/glossary.py` |
| Tools | `backend/tools.py` (22 typed tools) |
| Grounded answers | `backend/grounded.py` |
| Birth conversion | `backend/birth.py` |
| MCP | `mcp_server/server.py` |
| Upstream methodology docs | `docs/upstream/PREDICTION_WORKFLOW.md`, `docs/upstream/CALCULATION_PROFILE.md` |
| Pipeline spec | `INTERPRETATION_PIPELINE.md` |
| Python tests | `tests/test_jimmy_tools.py`, `tests/test_wasm_parity.py`, `tests/test_benchmarks.py`, `tests/test_promise_parity.py`, `tests/test_synthesis.py`, `tests/test_rules_evaluator.py`, `tests/test_query_router.py`, `tests/test_mcp_tools.py` |
| Dev launcher | `scripts/start_dev.sh` |
| License / attribution | `LICENSE.txt`, `NOTICE` |

## Done

- Renamed the empty `AstroApp` folder to `JimmyAstroApp`, vendored the toolkit & web app, and rebranded the UI.
- Archived upstream `PREDICTION_WORKFLOW.md` & `CALCULATION_PROFILE.md` in `docs/upstream/` and wrote `INTERPRETATION_PIPELINE.md`.
- Achieved **6-ayanamsa parity** (`lahiri`, `raman`, `krishnamurti`, `true_citra`, `true_pushya`, `yukteshwar`) between browser WASM and Python.
- Built the unified `promise.py` port, **7-layer Chart Synthesis Ledger**, 6 classical Parashari JSON rule packs, and **108 / 144 / 27** classical lookup tables.
- Built `query_router.py` (intent + Sanskrit alias/house/varga/yoga extraction + Targeted Evidence Packet) and upgraded `grounded.py` so non-AI answers are genuinely question-specific.
- Expanded `tools.py` & `mcp_server/server.py` to **22 typed tools** with auto-injected `birth`/`settings` for in-app Chat.
- Upgraded `chat.py` to a **3-round tool-calling budget** with forced final synthesis (`tool_choice: "none"`), explicit `ai_error` logging/reporting, and retry-without-tools on `400`/`422`.
- Built **Guidance Report** (`/p/:id/guidance`), per-message AI/Grounded badges, **What was analyzed** inspector (with `R1–R3` MCP tool trace), Sanskrit glossary drawer, and `localStorage` chat/snapshot persistence with JSON export.
- Verified live `gemini-3.5-flash-lite` OpenAI-compatible call against the Targeted Evidence Packet.
- Tests: **30/30 Python tests passed** · **31/31 web test files passed** · `tsc` typecheck & `vite build` clean (109 precached PWA entries).
- Pushed to GitHub `main` (commit `e7d4a54`): https://github.com/jay10prajapati/JimmyAstroApp
- GitHub Pages: https://jay10prajapati.github.io/JimmyAstroApp/ (calculation screens only; Chat & Guidance Report need the local API)

## Not done yet / Deferred

- Populate `docs/classical_texts/` with user-supplied classical texts/excerpts for richer local RAG citations.
- Health/medical interpretations and Upaya/remedies (gemstones, mantras, charity) remain deferred.
- Jaimini, KP sub-lord, and Nadi systems remain deferred beyond what is already in `vedic_toolkit`.
- Non-English translations for the new rule packs, Guidance Report, and Chat prose remain deferred (existing 5-language UI chrome is preserved).
- MCP is a local stdio server, not a public hosted service.

## Out of scope for the current build

- Redesigning the inherited calculation screens
- Clinical mental-health scoring or medical advice
- Paid consultations or a matching marketplace
- Claiming scientific proof of astrology
- A commercial astrology API

## How to continue

Start the next discussion from this page, then change only the section that moved.

Current local run:

- One-command dev launcher (backend + UI): `./scripts/start_dev.sh`
- UI only: `cd web && npm run dev`
- Chat & Report API only: `source .venv/bin/activate && python -m backend.app`
- MCP server: `source .venv/bin/activate && python -m mcp_server.server`
