// Pure-TypeScript declarative rule evaluator for the 6 shared Parashari JSON packs.
// Mirrors backend/rules/evaluator.py so browser and Python agree on every rule.
// SPDX-License-Identifier: AGPL-3.0-or-later
import type { StoredFinding } from '@/state/chatStore'
import { SIGN_LORDS } from '@/engine/core'
import type { Planet } from '@/engine/types'
import knowledge from './generated/knowledge.json'
import { SIGN_NAMES, type BrowserLedger } from './synthesis'

interface RuleDef {
  id: string
  domain: string
  title: string
  polarity?: string
  condition: Record<string, unknown>
  traditional_text: string
  coaching_text: string
  source: string
  depends_on_varga?: string[]
  strength_modifiers?: { when: Record<string, unknown>; effect?: string; note: string }[]
  exceptions_or_conflicts?: { when: Record<string, unknown>; note: string; cancels?: boolean }[]
}

const VALID_DOMAINS = ['core', 'mind', 'career', 'timing', 'relationships', 'wealth_dharma'] as const

function houseLord(ledger: BrowserLedger, house: number): Planet {
  return SIGN_LORDS[(ledger.lagna.sign_index + house - 1) % 12] as Planet
}

function resolvePlanet(ledger: BrowserLedger, ref: string): Planet | null {
  if (ref.startsWith('lord_')) {
    const h = Number(ref.slice(5))
    return Number.isInteger(h) && h >= 1 && h <= 12 ? houseLord(ledger, h) : null
  }
  if (ref === 'amatyakaraka' || ref === 'atmakaraka') {
    // Degrees in sign descending: 0 = AK, 1 = AmK (7 classical planets)
    const seven: Planet[] = ['Sun', 'Moon', 'Mars', 'Mercury', 'Jupiter', 'Venus', 'Saturn']
    const ranked = [...seven].sort((a, b) => ledger.planets[b].degree_in_sign - ledger.planets[a].degree_in_sign)
    return ref === 'atmakaraka' ? ranked[0]! : ranked[1]!
  }
  return ref in ledger.planets ? (ref as Planet) : null
}

function evalPred(cond: Record<string, unknown>, ledger: BrowserLedger): boolean {
  if (!cond) return false
  const op = String(cond.op ?? '')
  if (op === 'all') return ((cond.items as Record<string, unknown>[]) ?? []).every((sub) => evalPred(sub, ledger))
  if (op === 'any') return ((cond.items as Record<string, unknown>[]) ?? []).some((sub) => evalPred(sub, ledger))
  if (op === 'not') return !evalPred((cond.item as Record<string, unknown>) ?? {}, ledger)
  if (op === 'always') return true

  if (op === 'planet_in_houses') {
    const p = resolvePlanet(ledger, String(cond.planet ?? ''))
    if (!p) return false
    const from = String(cond.from ?? 'lagna')
    const key = from === 'moon' ? 'house_from_moon' : from === 'sun' ? 'house_from_sun' : 'house_from_lagna'
    const houses = (cond.houses as number[]) ?? []
    return houses.includes(ledger.planets[p][key])
  }
  if (op === 'planet_dignity_in') {
    const p = resolvePlanet(ledger, String(cond.planet ?? ''))
    if (!p) return false
    return ((cond.dignities as string[]) ?? []).includes(ledger.strengths[p].dignity)
  }
  if (op === 'planet_shadbala_strong') {
    const p = resolvePlanet(ledger, String(cond.planet ?? ''))
    if (!p) return false
    return Boolean(ledger.strengths[p].shadbala_strong) === Boolean(cond.value ?? true)
  }
  if (op === 'planet_combust') {
    const p = resolvePlanet(ledger, String(cond.planet ?? ''))
    if (!p) return false
    return ledger.strengths[p].combust === Boolean(cond.value ?? true)
  }
  if (op === 'planet_retrograde') {
    const p = resolvePlanet(ledger, String(cond.planet ?? ''))
    if (!p) return false
    return ledger.planets[p].retrograde === Boolean(cond.value ?? true)
  }
  if (op === 'planet_is_yogakaraka') {
    const p = resolvePlanet(ledger, String(cond.planet ?? ''))
    return Boolean(p && ledger.promise[p].yogakaraka)
  }
  if (op === 'planet_functional_role') {
    const p = resolvePlanet(ledger, String(cond.planet ?? ''))
    if (!p) return false
    return ((cond.roles as string[]) ?? []).includes(ledger.promise[p].role)
  }
  if (op === 'planet_vipareeta') {
    const p = resolvePlanet(ledger, String(cond.planet ?? ''))
    return Boolean(p && ledger.promise[p].vipareeta)
  }
  if (op === 'has_yoga') {
    const needle = String(cond.name ?? '').toLowerCase()
    return ledger.met_yogas.some((y) => y.name.toLowerCase() === needle)
  }
  if (op === 'has_any_yoga_in_category') {
    const cat = String(cond.category ?? '').toLowerCase()
    return ledger.met_yogas.some((y) => y.category.toLowerCase() === cat)
  }
  if (op === 'has_sign_exchange') return ledger.sign_exchanges.length > 0
  if (op === 'lords_conjunct') {
    const a = resolvePlanet(ledger, String(cond.a ?? ''))
    const b = resolvePlanet(ledger, String(cond.b ?? ''))
    if (!a || !b || a === b) return false
    return ledger.conjunctions.some((c) => c.planets.includes(a) && c.planets.includes(b))
  }
  if (op === 'planet_aspects_planet') {
    const src = resolvePlanet(ledger, String(cond.from ?? ''))
    const dst = resolvePlanet(ledger, String(cond.to ?? ''))
    if (!src || !dst || src === dst) return false
    return ledger.graha_aspects.some((a) => a.from === src && a.to === dst)
  }
  if (op === 'sav_house_at_least') {
    const h = Number(cond.house ?? 1)
    const min = Number(cond.min ?? 28)
    const signName = SIGN_NAMES[(ledger.lagna.sign_index + h - 1) % 12]!
    return (ledger.sav_by_sign[signName] ?? 0) >= min
  }
  if (op === 'dasha_chain_effect') {
    return (ledger.timing.chain_promise?.effect ?? 0) === Number(cond.effect ?? 1)
  }
  if (op === 'saturn_phase_in') {
    return ((cond.phases as string[]) ?? []).includes(ledger.timing.saturn_phase ?? '')
  }
  return false
}

export function evaluateDomain(domain: string, ledger: BrowserLedger): StoredFinding[] {
  const rules = ((knowledge.packs as Record<string, RuleDef[]>)[domain] ?? [])
  const out: StoredFinding[] = []
  for (const rule of rules) {
    if (!evalPred(rule.condition, ledger)) continue
    const supporting: string[] = []
    const contradicting: string[] = []
    let cancelled = false
    for (const mod of rule.strength_modifiers ?? []) {
      if (evalPred(mod.when, ledger)) {
        if (mod.effect === 'contradicting') contradicting.push(mod.note)
        else supporting.push(mod.note)
      }
    }
    for (const exc of rule.exceptions_or_conflicts ?? []) {
      if (evalPred(exc.when, ledger)) {
        contradicting.push(exc.note)
        if (exc.cancels) cancelled = true
      }
    }
    const tags: string[] = []
    if (cancelled) tags.push('cancelled')
    else if (supporting.length && contradicting.length) tags.push('mixed')
    else if (contradicting.length) tags.push('conflicting')
    else if (supporting.length) tags.push('converging')
    else tags.push((rule.polarity ?? 'neutral') === 'supportive' ? 'converging' : 'mixed')

    out.push({
      rule_id: rule.id,
      domain: rule.domain,
      title: rule.title,
      polarity: rule.polarity ?? 'neutral',
      traditional_text: rule.traditional_text,
      coaching_text: rule.coaching_text,
      source: rule.source,
      status_tags: tags,
      supporting_factors: supporting,
      contradicting_factors: contradicting,
      depends_on_varga: rule.depends_on_varga ?? [],
    })
  }
  return out
}

export function evaluateAllDomains(ledger: BrowserLedger): Record<string, StoredFinding[]> {
  const res: Record<string, StoredFinding[]> = {}
  for (const dom of VALID_DOMAINS) res[dom] = evaluateDomain(dom, ledger)
  return res
}
