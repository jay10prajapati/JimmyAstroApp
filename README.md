# JimmyAstroApp

**Live app: [https://jay10prajapati.github.io/JimmyAstroApp/](https://jay10prajapati.github.io/JimmyAstroApp/)**

JimmyAstroApp is a modified, open-source Vedic astrology app. It keeps the original calculation screens so you can inspect the chart, dashas, strengths, and daily guidance, then adds a chat layer for mind patterns, career strengths, goals, and practical self-improvement.

Originally created by Chethan ([https://github.com/chethandvg](https://github.com/chethandvg)). This repository is a modified version named JimmyAstroApp. See [NOTICE](NOTICE) and [LICENSE.txt](LICENSE.txt).

Traditional Jyotish indications are not validated predictions and are not medical, legal, financial, or psychiatric advice.

For the product idea, plan, and current implementation state, see [PROJECT.md](PROJECT.md).

## What you get

- Birth chart, divisional charts, panchanga, Vimsottari dashas
- Shadbala, yogas, Today / Week / Month / Year guidance
- Kundli matching and a printable report
- Chat that answers from **this person’s computed chart**, not generic sun-sign text
- A shared tool layer that the chat uses now and the MCP server reuses later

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

Terminal 1, calculation UI:

```bash
cd web
npm run dev
```

Open [http://localhost:5173/](http://localhost:5173/). If that port is busy, Vite will print the actual URL.

Terminal 2, chat API:

```bash
source .venv/bin/activate
python -m backend.app
```

The UI proxies `/api` to `http://127.0.0.1:8010`.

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
npm test
```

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
