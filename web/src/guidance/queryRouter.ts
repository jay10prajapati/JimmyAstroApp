// Pure-TypeScript Question Router, Entity Extractor & Targeted Evidence Packet Builder.
// Mirrors backend/query_router.py with enriched BM25 classical lookup.
// SPDX-License-Identifier: AGPL-3.0-or-later
import { SIGN_LORDS } from '@/engine/core'
import type { Planet } from '@/engine/types'
import type { StoredFinding } from '@/state/chatStore'
import knowledge from './generated/knowledge.json'
import { searchClassicalTexts, type RagHit } from './rag'
import { evaluateDomain } from './rules'
import { SIGN_NAMES, type BrowserLedger } from './synthesis'

const PLANET_ALIASES: Record<string, Planet> = {
  sun: 'Sun', surya: 'Sun', ravi: 'Sun',
  moon: 'Moon', chandra: 'Moon', soma: 'Moon',
  mars: 'Mars', mangal: 'Mars', mangala: 'Mars', kuja: 'Mars',
  mercury: 'Mercury', budha: 'Mercury',
  jupiter: 'Jupiter', guru: 'Jupiter', brihaspati: 'Jupiter',
  venus: 'Venus', shukra: 'Venus', sukra: 'Venus',
  saturn: 'Saturn', shani: 'Saturn', sani: 'Saturn',
  rahu: 'Rahu', 'north node': 'Rahu',
  ketu: 'Ketu', 'south node': 'Ketu',
}

const VARGA_ALIASES: Record<string, string> = {
  d1: 'D1', rasi: 'D1', rashi: 'D1',
  d2: 'D2', hora: 'D2',
  d9: 'D9', navamsa: 'D9', navamsha: 'D9',
  d10: 'D10', dashamsa: 'D10', dasamsa: 'D10', dashamsha: 'D10',
  d20: 'D20', vimshamsa: 'D20',
  d24: 'D24', chaturvimshamsa: 'D24',
  d27: 'D27', bhamsha: 'D27',
}

const INTENT_KEYWORDS: Record<string, string[]> = {
  relationships: ['marry', 'married', 'marriage', 'wedding', 'spouse', 'wife', 'husband', 'partner', 'relationship', 'love', 'romance', 'divorce'],
  career: ['career', 'job', 'work', 'boss', 'promotion', 'profession', 'business', 'startup', 'skill', 'office', 'vocation', 'role', 'goal'],
  wealth_dharma: ['wealth', 'money', 'finance', 'financial', 'income', 'salary', 'debt', 'invest', 'saving', 'rich', 'dharma', 'spiritual', 'purpose', 'fortune', 'luck'],
  education: ['education', 'study', 'exam', 'college', 'degree', 'learn', 'learning', 'school', 'university'],
  mind: ['mind', 'think', 'emotion', 'pattern', 'psychology', 'stress', 'anxiety', 'fear', 'lazy', 'laziness', 'procrastinat', 'focus', 'habit', 'sleep', 'overthink', 'mood', 'struggle', 'struggling', 'stuck'],
  timing: ['when', 'dasha', 'mahadasha', 'antardasha', 'transit', 'gochara', 'sade sati', 'right now', 'today', 'this year', 'this month', 'period', 'timing', 'current', 'future', 'next year'],
  home: ['home', 'property', 'mother', 'family', 'vehicle', 'car', 'land', 'comfort'],
  foreign: ['foreign', 'abroad', 'travel', 'relocat', 'visa', 'overseas', 'settle'],
}

const INTENT_DOMAINS: Record<string, string[]> = {
  relationships: ['relationships', 'core'],
  career: ['career', 'core'],
  wealth_dharma: ['wealth_dharma', 'core'],
  education: ['career', 'mind'],
  mind: ['mind', 'core'],
  timing: ['timing', 'core'],
  home: ['mind', 'core'],
  foreign: ['career', 'timing'],
}

const INTENT_HOUSES: Record<string, number[]> = {
  relationships: [7],
  career: [10, 6, 11],
  wealth_dharma: [2, 11, 9],
  education: [4, 5, 9],
  mind: [1, 4, 5],
  timing: [1, 10],
  home: [4],
  foreign: [12, 9],
}

const INTENT_PLANETS: Record<string, Planet[]> = {
  relationships: ['Venus', 'Jupiter'],
  career: ['Saturn', 'Sun', 'Mercury'],
  wealth_dharma: ['Jupiter', 'Venus'],
  education: ['Mercury', 'Jupiter'],
  mind: ['Moon', 'Mercury'],
  home: ['Moon', 'Venus'],
  foreign: ['Rahu', 'Saturn'],
}

const INTENT_RAG_TERMS: Record<string, string> = {
  relationships: 'D9 Navamsa marriage partnership',
  career: 'D10 Dashamsa career vocation',
  wealth_dharma: 'D2 Hora D20 Vimshamsa dharma wealth',
  education: 'D24 Chaturvimshamsa learning education',
  mind: 'D27 Bhamsha Kemadruma resilience',
  timing: 'Mahadasha Antardasha Gochara double transit',
  home: 'Ardhashtama home 4th',
  foreign: '12th Dusthana foreign dasha',
}

export interface PlanetDetailPacket {
  planet: Planet
  placement: BrowserLedger['planets'][Planet]
  role: string
  yogakaraka: boolean
  houses_owned: number[]
  dignity: string
  combust: boolean
  shadbala_ratio: number | null
  sav_in_sign: number
  conjunctions: { with: Planet; orb_deg: number }[]
  aspects_given: Planet[]
  aspects_received: Planet[]
  dispositor_chain: Planet[]
  dasha_active: boolean
  classical_planet_in_house: string | null
  classical_lord_in_house: string[]
}

export interface HouseDetailPacket {
  house: number
  sign: string
  lord: Planet
  lord_placed_in_house: number
  occupants: Planet[]
  sav_points: number
  classical_lord_note: string | null
}

export interface EvidencePacket {
  question: string
  intents: string[]
  entities: { planets: string[]; houses: number[]; signs: string[]; vargas: string[]; nakshatras: string[]; yogas: string[] }
  domains: string[]
  lagna: BrowserLedger['lagna']
  focused_planets: PlanetDetailPacket[]
  focused_houses: HouseDetailPacket[]
  findings: StoredFinding[]
  confirmation: BrowserLedger['confirmation']
  timing: BrowserLedger['timing']
  sensitivity_warnings: string[]
  rag_hits: RagHit[]
}

function escapeRe(s: string): string {
  return s.replace(/[.*+?^${}()|[\]\\]/g, '\\$&')
}

function lordInHouseText(owned: number, placed: number, lord: Planet): string | null {
  const d = (knowledge.houseDomain as Record<string, string>)[String(owned)]
  const e = (knowledge.targetEffect as Record<string, string>)[String(placed)]
  if (!d || !e) return null
  const label = owned === 1 ? '1st (Lagna) lord' : owned === 2 ? '2nd lord' : owned === 3 ? '3rd lord' : `${owned}th lord`
  return `${lord} (${label}) carries themes of ${d} into the ${placed}th house — so this area ${e}.`
}

export function planetDetail(planet: Planet, ledger: BrowserLedger): PlanetDetailPacket {
  const pl = ledger.planets[planet]
  const pr = ledger.promise[planet]
  const st = ledger.strengths[planet]
  const conjunctions = ledger.conjunctions
    .filter((c) => c.planets.includes(planet))
    .map((c) => ({ with: c.planets.find((x) => x !== planet)!, orb_deg: c.orb_deg }))
  const phMap = (knowledge.planetHouse as Record<string, Record<string, string>>)[planet]
  const lordNotes = pr.rules.map((owned) => lordInHouseText(owned, pl.house_from_lagna, planet)).filter((x): x is string => Boolean(x))
  const dashaActive = [ledger.timing.mahadasha?.lord, ledger.timing.antardasha?.lord, ledger.timing.pratyantardasha?.lord].includes(planet)
  return {
    planet,
    placement: pl,
    role: pr.role,
    yogakaraka: pr.yogakaraka,
    houses_owned: pr.rules,
    dignity: st.dignity,
    combust: st.combust,
    shadbala_ratio: st.shadbala_ratio,
    sav_in_sign: st.sav_in_sign,
    conjunctions,
    aspects_given: ledger.graha_aspects.filter((a) => a.from === planet).map((a) => a.to),
    aspects_received: ledger.graha_aspects.filter((a) => a.to === planet).map((a) => a.from),
    dispositor_chain: ledger.dispositor_chains[planet],
    dasha_active: dashaActive,
    classical_planet_in_house: phMap?.[String(pl.house_from_lagna)] ?? null,
    classical_lord_in_house: lordNotes,
  }
}

export function houseDetail(house: number, ledger: BrowserLedger): HouseDetailPacket {
  const signIdx = (ledger.lagna.sign_index + house - 1) % 12
  const sign = SIGN_NAMES[signIdx]!
  const lord = SIGN_LORDS[signIdx] as Planet
  const occupants = (Object.keys(ledger.planets) as Planet[]).filter((p) => ledger.planets[p].house_from_lagna === house)
  const lordHouse = ledger.planets[lord].house_from_lagna
  return {
    house,
    sign,
    lord,
    lord_placed_in_house: lordHouse,
    occupants,
    sav_points: ledger.sav_by_sign[sign] ?? 0,
    classical_lord_note: lordInHouseText(house, lordHouse, lord),
  }
}

export function buildEvidencePacket(message: string, ledger: BrowserLedger): EvidencePacket {
  const text = message.toLowerCase()
  const planets: Planet[] = []
  for (const [alias, canonical] of Object.entries(PLANET_ALIASES)) {
    if (new RegExp(`\\b${escapeRe(alias)}\\b`).test(text) && !planets.includes(canonical)) planets.push(canonical)
  }
  const houses: number[] = []
  for (const m of text.matchAll(/\b(1[0-2]|[1-9])(?:st|nd|rd|th)?\s*(?:house|bhava|lord)\b/g)) {
    const h = Number(m[1])
    if (!houses.includes(h)) houses.push(h)
  }
  const vargas: string[] = []
  for (const [alias, canonical] of Object.entries(VARGA_ALIASES)) {
    if (new RegExp(`\\b${escapeRe(alias)}\\b`).test(text) && !vargas.includes(canonical)) vargas.push(canonical)
  }
  const yogas = ledger.met_yogas
    .filter((y) => text.replace(/[_-]/g, ' ').includes(y.name.toLowerCase().replace(/[_-]/g, ' ')))
    .map((y) => y.name)

  const intents: string[] = []
  for (const [intent, kws] of Object.entries(INTENT_KEYWORDS)) {
    if (kws.some((kw) => text.includes(kw))) intents.push(intent)
  }
  if (planets.length) intents.push('planet_focus')
  if (houses.length) intents.push('house_focus')
  if (vargas.length) intents.push('varga_focus')
  if (yogas.length) intents.push('yoga_focus')
  if (!intents.length) intents.push('general_chart')

  const domains: string[] = []
  for (const intent of intents) {
    for (const dom of INTENT_DOMAINS[intent] ?? []) {
      if (!domains.includes(dom)) domains.push(dom)
    }
  }
  if (!domains.length) domains.push('core')

  const targetHouses: number[] = [...houses]
  for (const intent of intents) {
    for (const h of INTENT_HOUSES[intent] ?? []) {
      if (!targetHouses.includes(h)) targetHouses.push(h)
    }
  }
  const focusedHouses = targetHouses.slice(0, 4).map((h) => houseDetail(h, ledger))

  const targetPlanets: Planet[] = [...planets]
  for (const hd of focusedHouses) {
    if (!targetPlanets.includes(hd.lord)) targetPlanets.push(hd.lord)
    for (const occ of hd.occupants) if (!targetPlanets.includes(occ)) targetPlanets.push(occ)
  }
  for (const intent of intents) {
    for (const p of INTENT_PLANETS[intent] ?? []) {
      if (!targetPlanets.includes(p)) targetPlanets.push(p)
    }
  }
  if (!targetPlanets.length) targetPlanets.push('Moon', 'Sun')
  const focusedPlanets = targetPlanets.slice(0, 5).map((p) => planetDetail(p, ledger))

  const findings: StoredFinding[] = []
  for (const dom of domains.slice(0, 3)) findings.push(...evaluateDomain(dom, ledger))

  const ragParts: string[] = [message]
  for (const i of intents) if (INTENT_RAG_TERMS[i]) ragParts.push(INTENT_RAG_TERMS[i]!)
  ragParts.push(...vargas, ...yogas, ...planets)
  if (intents.some((i) => i === 'planet_focus' || i === 'house_focus' || i === 'general_chart')) {
    ragParts.push(`${ledger.lagna.sign} Lagna`)
  }
  const ragHits = searchClassicalTexts(ragParts.join(' '), 4)

  const sensitivityWarnings = ledger.bhava_chalit_cusp_warnings
    .filter((cw) => targetPlanets.includes(cw.planet as Planet))
    .map((cw) => `${cw.planet} is at ${cw.degree_in_sign}° ${cw.sign} (near sign cusp).`)

  const confirmation: BrowserLedger['confirmation'] = {}
  for (const dom of domains) {
    if (ledger.confirmation[dom]) confirmation[dom] = ledger.confirmation[dom]!
  }

  return {
    question: message,
    intents,
    entities: { planets, houses, signs: [], vargas, nakshatras: [], yogas },
    domains,
    lagna: ledger.lagna,
    focused_planets: focusedPlanets,
    focused_houses: focusedHouses,
    findings,
    confirmation,
    timing: ledger.timing,
    sensitivity_warnings: sensitivityWarnings,
    rag_hits: ragHits,
  }
}
