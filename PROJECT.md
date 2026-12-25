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

1. **Chat screen** at `/p/:id/chat`, beside Today / Week / Month / Year / Chart.
2. **Chat backend** on port `8010`. The UI proxies `/api` to it.
3. **Shared chart tools** used by chat now and MCP later.
4. **Psychology/career mapper** that turns chart, strengths, dasha, and natal promise into coaching evidence.
5. **Grounded fallback writer** when no AI key is set.
6. **MCP stdio server** wrapping the same tools.

Starter prompts:

- How does my mind usually work?
- What are my strongest skills for career?
- I want to achieve this goal. What path fits me?
- I am struggling with this. How can I use my strengths?
- What is working for me right now?

## Architecture

```text
Calculation screens  →  browser WASM engine  →  local profile
Chat screen          →  local chat API       →  Python toolkit tools
                                              →  psychology/career mapper
                                              →  AI model if key exists
                                              →  grounded writer otherwise
External AI agent    →  MCP server           →  same chart tools
```

Chat always computes tools first. The model, if used, is an interpreter, not a calculator.

## Shared tools

- `get_profile_chart`
- `get_strengths`
- `get_yogas`
- `get_natal_promise`
- `get_current_period`
- `get_timing_context`
- `get_psychology_pack`
- `get_career_pack`
- `check_birth_time_sensitivity`

Rules for answers:

1. If the question depends on this person, call tools first.
2. Do not invent placements, dashas, or yogas.
3. Use the open profile’s settings.
4. Cite computed factors behind major claims.
5. If indications conflict, say so.
6. If the profile is missing, ask for it.

## Accuracy layers

1. **Chart math:** WASM UI and Python toolkit.
2. **Birth data:** date, time, timezone, place, calculation settings.
3. **Interpretation:** traditional Jyotish used as coaching language.

Known limit: the Python chat/MCP engine currently supports Lahiri, Raman, and Krishnamurti. Other ayanamsas fall back to Lahiri with a warning. The chart screens still offer the fuller ayanamsa list.

## Privacy

- Calculation screens keep birth details in the browser.
- Chat sends the open profile’s birth details and the question to the **local** chat service so it can compute the chart.
- No account is required.
- Chat history currently stays in the page session, not on a server.
- MCP callers must supply birth details. The server does not silently read someone else’s stored profile.

## Implementation map

| Area | Location |
| --- | --- |
| Calculation UI | `web/` |
| Chat page | `web/src/pages/ChatPage.tsx` |
| Chat API | `backend/app.py`, `backend/chat.py` |
| Tools | `backend/tools.py` |
| Mapper | `backend/mapper.py` |
| Grounded answers | `backend/grounded.py` |
| Birth conversion | `backend/birth.py` |
| MCP | `mcp_server/server.py` |
| Python tests | `tests/test_jimmy_tools.py` |
| License / attribution | `LICENSE.txt`, `NOTICE` |

## Done

- Renamed the empty `AstroApp` folder to `JimmyAstroApp`.
- Vendored the existing web app and Python toolkit.
- Rebranded the UI as JimmyAstroApp.
- Kept the original calculation screens.
- Added chat, mapper, tool contract, grounded fallback, and MCP wrapper.
- Added AGPL/NOTICE/disclaimer/privacy copy.
- Browser-checked profile creation, Today, Week, Month, Year, Chart, Chat, Matching, Settings, About, and the report.
- Verified a sample chart: Asha, 12 May 1990, 06:00, Mysuru → Lagna Aries, Moon Scorpio / Jyeshtha.
- Python tests: 6 passed. Web tests: 442 passed.

## Not done yet

- Git has no commits yet. Nothing has been pushed.
- GitHub repo `JimmyAstroApp` has not been created. `gh` was not installed during the first build.
- No AI key is required, and none is configured by default.
- MCP is a local stdio server, not a public hosted service.
- Chat answers without a model are useful but still template-like.
- GitHub Pages is not published. If it is later, build with `VITE_BASE=/JimmyAstroApp/`.

## Out of scope for the first build

- Redesigning the calculation UI
- Clinical mental-health scoring
- Paid consultations or a matching marketplace
- Claiming scientific proof of astrology
- A commercial astrology API

## How to continue

Start the next discussion from this page, then change only the section that moved.

Current local run:

- UI: `cd web && npm run dev` (this machine last used `http://localhost:5174/`)
- Chat API: `source .venv/bin/activate && python -m backend.app`
- MCP: `python -m mcp_server.server`
