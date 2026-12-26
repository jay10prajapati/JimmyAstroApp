// Pure-TypeScript 7-Layer Chart Synthesis Ledger built directly on the WASM engine outputs.
// Mirrors backend/synthesis.py so GitHub Pages runs 100% server-free.
// SPDX-License-Identifier: AGPL-3.0-or-later
import { ashtakavarga } from '@/engine/ashtakavarga'
import { houseFrom, SIGN_LORDS } from '@/engine/core'
import { dashaChainAt } from '@/engine/dasha'
import { chainPromise, type LordPromise, type NatalAnalysis } from '@/engine/promise'
import type { Chart, DashaPeriod, Planet, SignIndex } from '@/engine/types'
import { PLANETS } from '@/engine/types'

export const SIGN_NAMES = [
  'Aries', 'Taurus', 'Gemini', 'Cancer', 'Leo', 'Virgo',
  'Libra', 'Scorpio', 'Sagittarius', 'Capricorn', 'Aquarius', 'Pisces',
] as const

export const KEY_VARGAS = ['D1', 'D2', 'D9', 'D10', 'D20', 'D24', 'D27'] as const
const DOMAIN_VARGAS: Record<string, string[]> = {
  core: ['D1', 'D9'],
  mind: ['D1', 'D27'],
  career: ['D1', 'D10', 'D24'],
  relationships: ['D1', 'D9'],
  wealth_dharma: ['D1', 'D2', 'D20'],
  timing: ['D1'],
}
const DOMAIN_HOUSES: Record<string, number[]> = {
  core: [1, 5, 9],
  mind: [1, 4, 5],
  career: [3, 6, 10, 11],
  relationships: [7],
  wealth_dharma: [2, 9, 11, 12],
  timing: [1, 10],
}

export interface PlanetPlacement {
  sign: string
  sign_index: SignIndex
  degree_in_sign: number
  longitude: number
  house_from_lagna: number
  house_from_moon: number
  house_from_sun: number
  nakshatra: string | null
  pada: number | null
  nakshatra_lord: string | null
  retrograde: boolean
  near_cusp: boolean
  vargas: Record<string, string>
}

export interface BrowserLedger {
  lagna: PlanetPlacement
  planets: Record<Planet, PlanetPlacement>
  bhava_chalit_cusp_warnings: { planet: string; sign: string; degree_in_sign: number; note: string }[]
  badhaka_sign: string
  badhaka_lord: Planet
  maraka_lords: Planet[]
  promise: Record<Planet, LordPromise>
  strengths: Record<Planet, {
    dignity: string
    combust: boolean
    shadbala_ratio: number | null
    shadbala_strong: boolean | null
    sav_in_sign: number
  }>
  sav_by_sign: Record<string, number>
  conjunctions: { planets: [Planet, Planet]; sign: string; house: number; orb_deg: number }[]
  graha_aspects: { from: Planet; to: Planet; mutual: boolean; orb_deg: number }[]
  sign_exchanges: [Planet, Planet][]
  dispositor_chains: Record<Planet, Planet[]>
  met_yogas: { name: string; category: string; participants: string[]; status: string }[]
  confirmation: Record<string, {
    frames_checked: string[]
    houses: number[]
    house_lords: Planet[]
    supporting: string[]
    contradicting: string[]
    status_tags: string[]
    unstable_vargas: string[]
  }>
  timing: {
    mahadasha: { lord: Planet; start?: string; end?: string } | null
    antardasha: { lord: Planet; start?: string; end?: string } | null
    pratyantardasha: { lord: Planet; start?: string; end?: string } | null
    chain_promise: { score: number; effect: number; fromMain: number | null } | null
    saturn_phase: string | null
  }
}

function planetaryAspects(planet: Planet, sign: SignIndex): SignIndex[] {
  const offsets: number[] = [6] // 7th house
  if (planet === 'Mars') offsets.push(3, 7) // 4th, 8th
  else if (planet === 'Jupiter' || planet === 'Rahu' || planet === 'Ketu') offsets.push(4, 8) // 5th, 9th
  else if (planet === 'Saturn') offsets.push(2, 9) // 3rd, 10th
  return offsets.map((off) => (sign + off) % 12)
}

function badhakaSign(asc: SignIndex): SignIndex {
  const mode = asc % 3
  if (mode === 0) return (asc + 10) % 12 // movable -> 11th
  if (mode === 1) return (asc + 8) % 12 // fixed -> 9th
  return (asc + 6) % 12 // dual -> 7th
}

function jdToIso(jd: number): string {
  return new Date((jd - 2440587.5) * 86400000).toISOString().slice(0, 10)
}

function orb(a: number, b: number): number {
  return Math.round(Math.abs((a % 30) - (b % 30)) * 100) / 100
}

function buildDispositorChains(signs: Record<Planet, SignIndex>): Record<Planet, Planet[]> {
  const out = {} as Record<Planet, Planet[]>
  for (const p of PLANETS) {
    const chain: Planet[] = [p]
    let curr: Planet = p
    for (let i = 0; i < 9; i++) {
      const nxt = SIGN_LORDS[signs[curr]] as Planet
      if (nxt === curr || chain.includes(nxt)) break
      chain.push(nxt)
      curr = nxt
    }
    out[p] = chain
  }
  return out
}

export function buildBrowserLedger(
  chart: Chart,
  dashas: readonly DashaPeriod[],
  natal: Pick<NatalAnalysis, 'yogas' | 'promise'>,
  atJd?: number,
): BrowserLedger {
  const asc = chart.positions.Asc.sign
  const moonSign = chart.positions.Moon.sign
  const sunSign = chart.positions.Sun.sign
  const av = ashtakavarga(chart.vargas[1]!)
  const savBySign: Record<string, number> = {}
  SIGN_NAMES.forEach((name, idx) => { savBySign[name] = av.sav[idx] ?? 0 })

  const signs = {} as Record<Planet, SignIndex>
  for (const p of PLANETS) signs[p] = chart.positions[p].sign

  const cuspWarnings: BrowserLedger['bhava_chalit_cusp_warnings'] = []
  const toPlacement = (body: Planet | 'Asc'): PlanetPlacement => {
    const pos = chart.positions[body]
    const deg = Math.round(pos.degree * 100) / 100
    const near = deg < 3 || deg > 27
    if (near && body !== 'Asc') {
      cuspWarnings.push({
        planet: body,
        sign: SIGN_NAMES[pos.sign]!,
        degree_in_sign: deg,
        note: 'Within 3° of sign boundary; house placement may shift under Bhava Chalit / unequal house systems.',
      })
    }
    const vargas: Record<string, string> = {}
    for (const v of KEY_VARGAS) {
      const n = Number(v.slice(1))
      vargas[v] = SIGN_NAMES[chart.vargas[n]?.[body] ?? pos.sign]!
    }
    return {
      sign: SIGN_NAMES[pos.sign]!,
      sign_index: pos.sign,
      degree_in_sign: deg,
      longitude: Math.round(pos.longitude * 10000) / 10000,
      house_from_lagna: houseFrom(asc, pos.sign),
      house_from_moon: houseFrom(moonSign, pos.sign),
      house_from_sun: houseFrom(sunSign, pos.sign),
      nakshatra: pos.nakshatra?.name ?? null,
      pada: pos.nakshatra?.pada ?? null,
      nakshatra_lord: pos.nakshatra?.lord ?? null,
      retrograde: pos.retrograde,
      near_cusp: near,
      vargas,
    }
  }

  const planets = {} as Record<Planet, PlanetPlacement>
  const strengths = {} as BrowserLedger['strengths']
  for (const p of PLANETS) {
    planets[p] = toPlacement(p)
    const pr = natal.promise[p]
    strengths[p] = {
      dignity: pr.dignity,
      combust: pr.combust,
      shadbala_ratio: pr.strengthRatio === null ? null : Math.round(pr.strengthRatio * 1000) / 1000,
      shadbala_strong: pr.strengthRatio === null ? null : pr.strengthRatio >= 1,
      sav_in_sign: av.sav[signs[p]] ?? 0,
    }
  }

  const conjunctions: BrowserLedger['conjunctions'] = []
  const grahaAspects: BrowserLedger['graha_aspects'] = []
  const signExchanges: [Planet, Planet][] = []
  for (let i = 0; i < PLANETS.length; i++) {
    const p = PLANETS[i]!
    const pAsp = planetaryAspects(p, signs[p])
    for (let j = i + 1; j < PLANETS.length; j++) {
      const q = PLANETS[j]!
      if (signs[p] === signs[q]) {
        conjunctions.push({
          planets: [p, q],
          sign: SIGN_NAMES[signs[p]]!,
          house: houseFrom(asc, signs[p]),
          orb_deg: orb(chart.positions[p].longitude, chart.positions[q].longitude),
        })
      }
      if (p !== 'Rahu' && p !== 'Ketu' && q !== 'Rahu' && q !== 'Ketu') {
        if (SIGN_LORDS[signs[p]] === q && SIGN_LORDS[signs[q]] === p) signExchanges.push([p, q])
      }
    }
    for (const q of PLANETS) {
      if (p === q) continue
      if (pAsp.includes(signs[q])) {
        grahaAspects.push({
          from: p,
          to: q,
          mutual: planetaryAspects(q, signs[q]).includes(signs[p]),
          orb_deg: orb(chart.positions[p].longitude, chart.positions[q].longitude),
        })
      }
    }
  }

  const metYogas = natal.yogas
    .filter((y) => y.status === 'conditions_met')
    .map((y) => ({ name: y.name, category: y.category, participants: [...y.participants], status: y.status }))

  const bSign = badhakaSign(asc)
  const marakaLords = Array.from(new Set([SIGN_LORDS[(asc + 1) % 12] as Planet, SIGN_LORDS[(asc + 6) % 12] as Planet]))

  // 3-frame confirmation
  const confirmation: BrowserLedger['confirmation'] = {}
  for (const [domain, vargas] of Object.entries(DOMAIN_VARGAS)) {
    const houses = DOMAIN_HOUSES[domain]!
    const lords = Array.from(new Set(houses.map((h) => SIGN_LORDS[(asc + h - 1) % 12] as Planet)))
    const supporting: string[] = []
    const contradicting: string[] = []
    for (const lord of lords) {
      const pr = natal.promise[lord]
      const st = strengths[lord]
      if (pr.effect > 0) supporting.push(`${lord} (lord of ${pr.rules.join(', ')}) has supportive promise (${pr.score >= 0 ? '+' : ''}${pr.score.toFixed(2)})`)
      else if (pr.effect < 0) contradicting.push(`${lord} (lord of ${pr.rules.join(', ')}) faces challenge (${pr.score.toFixed(2)})`)
      if (st.combust) contradicting.push(`${lord} is combust`)
      if (st.dignity === 'debilitated') contradicting.push(`${lord} is debilitated in ${planets[lord].sign}`)
      else if (['exalted', 'own', 'moolatrikona'].includes(st.dignity)) supporting.push(`${lord} has strong dignity (${st.dignity})`)
      if (pr.rules.some((h) => houses.includes(h)) && [6, 8, 12].includes(planets[lord].house_from_lagna) && !pr.vipareeta) {
        contradicting.push(`${lord} placed in dusthana house ${planets[lord].house_from_lagna}`)
      }
    }
    const tags: string[] = []
    if (supporting.length && !contradicting.length) tags.push('converging')
    else if (contradicting.length && !supporting.length) tags.push('conflicting')
    else tags.push('mixed')
    confirmation[domain] = {
      frames_checked: ['D1_lagna', 'chandra_lagna', ...vargas.slice(1)],
      houses,
      house_lords: lords,
      supporting,
      contradicting,
      status_tags: tags,
      unstable_vargas: [],
    }
  }

  // Timing activation from current JD
  const nowJd = atJd ?? Date.now() / 86400000 + 2440587.5
  const chain = dashaChainAt(dashas, nowJd)
  const md = chain[0] ?? null
  const ad = chain[1] ?? null
  const pd = chain[2] ?? null
  const cp = chain.length >= 2 ? chainPromise(natal.promise, chain.map((x) => x.lord), chart.positions) : null

  return {
    lagna: toPlacement('Asc'),
    planets,
    bhava_chalit_cusp_warnings: cuspWarnings,
    badhaka_sign: SIGN_NAMES[bSign]!,
    badhaka_lord: SIGN_LORDS[bSign] as Planet,
    maraka_lords: marakaLords,
    promise: natal.promise,
    strengths,
    sav_by_sign: savBySign,
    conjunctions,
    graha_aspects: grahaAspects,
    sign_exchanges: signExchanges,
    dispositor_chains: buildDispositorChains(signs),
    met_yogas: metYogas,
    confirmation,
    timing: {
      mahadasha: md ? { lord: md.lord, start: jdToIso(md.startJd), end: jdToIso(md.endJd) } : null,
      antardasha: ad ? { lord: ad.lord, start: jdToIso(ad.startJd), end: jdToIso(ad.endJd) } : null,
      pratyantardasha: pd ? { lord: pd.lord, start: jdToIso(pd.startJd), end: jdToIso(pd.endJd) } : null,
      chain_promise: cp,
      saturn_phase: null,
    },
  }
}
