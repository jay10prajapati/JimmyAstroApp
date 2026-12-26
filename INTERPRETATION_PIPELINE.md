# JimmyAstroApp — 7-Layer Interpretation Pipeline

> This document extends the upstream methodology archived in [docs/upstream/PREDICTION_WORKFLOW.md](docs/upstream/PREDICTION_WORKFLOW.md) and [docs/upstream/CALCULATION_PROFILE.md](docs/upstream/CALCULATION_PROFILE.md) (originally by Chethan, `chethandvg`).
> SPDX-License-Identifier: AGPL-3.0-or-later

## Purpose

Before JimmyAstroApp emits a single sentence of traditional Jyotish interpretation or self-reflection coaching, it builds a deterministic **7-Layer Chart Synthesis Ledger** (`backend/synthesis.py`). No black-box net score is allowed to hide conflicting classical evidence.

## The 7 Layers

1. **Placement & Birth-Time Stability**
   - Sign, degree, whole-sign house from Lagna (D1), Moon (Chandra Lagna), and Sun (Surya Lagna)
   - Nakshatra, pada, nakshatra lord, retrograde status
   - Key divisional placements: `D1`, `D2`, `D9`, `D10`, `D20`, `D24`, `D27`
   - Birth-time sensitivity (`±5 min`, 30s steps): flags any unstable varga/lagna placement as `time_sensitive`
   - **Bhava Chalit cusp note**: flags planets within `3°` of a sign boundary (`degree < 3` or `degree > 27`) where house placement may shift under unequal house systems

2. **Lordship & Functional Role**
   - Whole-sign houses owned by each planet
   - Classical functional nature from P. V. R. Narasimha Rao Table 30 (`benefic`, `neutral`, `malefic`, `yogakaraka`, `unclassified`)
   - Badhaka sign & lord, Maraka houses (2nd/7th lords)
   - Rahu/Ketu dispositor (sign lord), co-occupants, and aspecting planets

3. **Dignity & Strength**
   - Degree dignity (`exalted`, `moolatrikona`, `own`, `debilitated`, compound relation / *Panchadha Maitri*)
   - Combustion status and separation orb from the Sun
   - Age, alertness, mood, and activity avasthas
   - Shadbala total & `ratio_to_requirement` (under the declared Raman/Sripati profile)
   - Vimsopaka scores (Shadvarga / Saptavarga / Dasavarga / Shodasavarga)
   - Ashtakavarga: Bhinna (BAV) and Sarva (SAV) bindus by sign/house

4. **Interactions (How Planets Affect Each Other)**
   - Same-sign conjunctions with degree separation orb
   - Parashari *graha drishti* (one-way & mutual aspects with degree orb)
   - *Rasi drishti* (sign aspects)
   - *Parivartana* (sign exchanges)
   - *Argala* & *Virodha-argala* by house
   - Dispositor chains & mutual loops

5. **Yogas & Exceptions (`yoga_review`)**
   - All `conditions_met` yogas from `vedic_toolkit/yogas.py`
   - Paired directly with `yoga_review` weakening factors (combustion, debilitation, inimical sign, functional malefic influences, wide orb > 6°)
   - Explicit classical exceptions (e.g., Kemadruma angular exception, Daridra trinal relief, Gaja-Kesari alternative)
   - Preserves `pending_mercury_nature` ties instead of picking an arbitrary winner

6. **3-Frame Multi-Layer Confirmation**
   - Every major life domain cross-checks **D1 Lagna + Chandra Lagna (Moon chart) + Topical Varga**:
     - `core`: D1 + Moon + D9
     - `mind`: D1 (1st/4th/5th) + Moon/Mercury + D27
     - `career`: D1 (10th/3rd/6th/11th) + Moon + D10 / D24
     - `relationships`: D1 (7th) + Moon + D9
     - `wealth_dharma`: D1 (2nd/9th/11th/12th) + Moon + D2 / D20
     - `timing`: active Vimshottari MD/AD/PD + Gochara from Moon + SAV

7. **Timing Activation**
   - Running Vimshottari Mahadasha / Antardasha / Pratyantardasha + `chain_promise` (unified port of `web/src/engine/promise.ts`)
   - Gochara transits from natal Moon & Lagna with Ashtakavarga transit support
   - Saturn phase (Sade Sati, Ashtama, Ardhashtama)
   - Annual solar return (Varshaphal) summary: Muntha, year-lord candidates

## Explicit Status Tags

Every rule finding carries one or more explicit evidence tags:

| Tag | Meaning |
| --- | --- |
| `converging` | Multiple layers/frames support the indication with no major opposing factor |
| `mixed` | Both meaningful supporting and limiting factors are present |
| `conflicting` | A strong opposing rule or affliction directly counters this indication |
| `cancelled` | A classical exception or severe impairment neutralises/qualifies the base pattern |
| `pending_tie` | Source rules leave an unresolved ambiguity (e.g., Mercury benefic/malefic tie) |
| `time_sensitive` | Depends on a varga or lagna that shifts within `±5 min` of birth time |

## Dual-Mode Output Contract

Every rule in `backend/rules/packs/*.json` provides **both**:
- `traditional_text` — classical Parashari Jyotish phrasing (retaining transliterated Sanskrit terms with glossary lookup)
- `coaching_text` — grounded, non-fatalistic self-reflection and practical coaching language
- `source` — explicit classical text/chapter/page citation
- `strength_modifiers` — Shadbala, dignity, combustion, avastha qualifiers
- `exceptions_or_conflicts` — cancelling conditions or opposing rule IDs
