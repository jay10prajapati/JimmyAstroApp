# JimmyAstroApp

**Live app: [https://jay10prajapati.github.io/JimmyAstroApp/](https://jay10prajapati.github.io/JimmyAstroApp/)**

JimmyAstroApp is a modified, open-source Vedic astrology app. It keeps the original calculation screens so you can inspect the chart, dashas, strengths, and daily guidance, then adds a chat layer for mind patterns, career strengths, goals, and practical self-improvement.

Originally created by Chethan ([https://github.com/chethandvg](https://github.com/chethandvg)). This repository is a modified version named JimmyAstroApp. See [NOTICE](NOTICE) and [LICENSE.txt](LICENSE.txt).

Traditional Jyotish indications are not validated predictions and are not medical, legal, financial, or psychiatric advice.

For the product idea, plan, and current implementation state, see [PROJECT.md](PROJECT.md).

## What you get

- **Accurate sidereal calculations** (6-ayanamsa parity across WASM UI & Python: Lahiri, Raman, Krishnamurti, True Citra, True Pushya, Yukteshwar)
- **Full inherited screens:** Birth chart (North/South), 20 divisional charts (D1–D60), panchanga, Shadbala, Ashtakavarga, yogas, Vimsottari dashas, Varshaphal, Kundli matching, Today / Week / Month / Year forecasts, printable report, and 5 UI languages (EN, HI, KN, TA, TE)
- **7-Layer Chart Synthesis Ledger** (`backend/synthesis.py` + `INTERPRETATION_PIPELINE.md`) combining placement & ±5 min stability, Bhava Chalit cusp warnings, lordships & functional nature, dignity/combustion/avasthas/Shadbala/Vimsopaka/Ashtakavarga, interactions (conjunctions, Graha & Rasi aspects, Parivartana, Argala), yogas & exceptions (`pending_mercury_nature` preserved), 3-frame confirmation (`D1 + Moon + Topical Varga`), and timing activation
- **Dual-mode Guidance Report** (`#/p/:id/guidance`) — toggle between **Traditional Jyotish** and **Self-Reflection Coaching** across 6 domains with status badges (`converging`, `mixed`, `conflicting`, `cancelled`, `pending_tie`, `time_sensitive`), supporting vs. contradicting factors, Sanskrit glossary, and local snapshot/JSON export
- **Smart Chat (`#/p/:id/chat`)** with:
  - Question Router & Entity Extractor (`backend/query_router.py`) recognizing intents, planets (incl. Sanskrit aliases like `Shani`, `Guru`, `Mangal`, `Shukra`), houses (1–12), signs, nakshatras, vargas, and yogas
  - Classical lookup tables (108 planet-in-house, 144 house-lord-in-house, 27 Nakshatra profiles) + heading-aware **BM25 RAG** over 5 curated Parashari `.md` packs in `docs/classical_texts/` (plus a gitignored `local/` folder for personal notes)
  - Optional **OpenAI-compatible AI** (OpenAI, Gemini, Ollama, LM Studio, OpenRouter) with a strict **3-round tool budget** + forced final synthesis (`tool_choice: "none"`)
  - Per-message mode badges (**`AI · model`**, **`Grounded · AI fallback`**, **`Grounded · no AI`**), visible `ai_error` callout on fallback, collapsible **What was analyzed** inspector (`R1–R3` MCP trace), and `localStorage` chat history
- **22 typed MCP tools** shared identically between in-app Chat and the local stdio MCP server (`mcp_server/server.py`)

## Requirements

- Node.js 20.19 or newer (22+ recommended)
- Python 3.10 or newer
- npm

## Setup

Clone or open this folder. The project folder name should stay `JimmyAstroApp`.

```bash
cd JimmyAstroApp
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
python -m pip install -r backend/requirements.txt
cd web
npm ci
cd ..
```

Optional AI model:

```bash
cp .env.example .env
# put your key in JIMMY_AI_API_KEY
```

If no key is set, chat still works. Answers are written from the computed chart evidence.

Chat AI is off by default. Turn **AI on** in Chat or Settings when you want model-written answers. Leave it off to keep API usage down during testing.

## Run

One-command local launch (starts both Python API on `127.0.0.1:8010` and Vite UI):

```bash
./scripts/start_dev.sh
```

Or start them separately:

Terminal 1, calculation UI:

```bash
cd web
npm run dev
```

Open [http://localhost:5173/](http://localhost:5173/). If that port is busy, Vite will print the actual URL.

Terminal 2, chat & report API:

```bash
source .venv/bin/activate
python -m backend.app
```

The UI proxies `/api` to `http://127.0.0.1:8010`.

## Adding personal classical notes (RAG)

JimmyAstroApp ships with 5 curated, copyright-safe Parashari `.md` packs in `docs/classical_texts/` (searched automatically with heading-aware BM25). To add your own personal `.md` or `.txt` study notes (without risking pushing copyrighted material to GitHub), drop them into `docs/classical_texts/local/` (already `.gitignore`d). See [docs/classical_texts/README.md](docs/classical_texts/README.md).

## MCP server

After the chat tools are available:

```bash
source .venv/bin/activate
python -m mcp_server.server
```

Example Cursor MCP config:

```json
{
  "mcpServers": {
    "jimmy-astro-app": {
      "command": "python",
      "args": ["-m", "mcp_server.server"],
      "cwd": "/absolute/path/to/JimmyAstroApp"
    }
  }
}
```

An agent must call these tools before answering a question about a specific person. Birth details are supplied by the caller; the server does not read another person’s stored profile.

## Tests

```bash
source .venv/bin/activate
python -m unittest discover -s tests -t .
cd web
npm run typecheck
npm test
npm run build
```

Current baseline: **37/37 Python tests** (parity, benchmarks, unified promise, 7-layer synthesis, rules evaluator, query router, 22 MCP tools, BM25 RAG) and **31/31 web test files**.

## Docs

- [PROJECT.md](PROJECT.md) — product plan, architecture, 22-tool contract, and current state
- [INTERPRETATION_PIPELINE.md](INTERPRETATION_PIPELINE.md) — 7-layer Chart Synthesis Ledger specification
- [docs/upstream/](docs/upstream/) — archived upstream `PREDICTION_WORKFLOW.md` and `CALCULATION_PROFILE.md`
- [docs/classical_texts/README.md](docs/classical_texts/README.md) — curated Parashari `.md` packs and BM25 RAG guide

## GitHub Pages

The calculation screens are published at [https://jay10prajapati.github.io/JimmyAstroApp/](https://jay10prajapati.github.io/JimmyAstroApp/). Pushes to `main` that change `web/` deploy automatically.

GitHub Pages hosts the static browser app only. Chat still needs the local Python API, so use Chat from a local run.

Local development uses `/` as the Vite base path. A Pages build needs:

```bash
cd web
VITE_BASE=/JimmyAstroApp/ npm run build
```

## License

AGPL-3.0-or-later, with the additional attribution terms in [NOTICE](NOTICE).
