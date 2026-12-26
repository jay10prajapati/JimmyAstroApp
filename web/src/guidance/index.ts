// Server-free browser facade combining the existing WASM engine with the pure-TS
// 7-layer ledger, rule packs, BM25 RAG, Question Router, grounded writer, and BYO AI client.
// SPDX-License-Identifier: AGPL-3.0-or-later
import type { BirthInput, Settings } from '@/engine/types'
import { runEngine } from '@/lib/engine'
import type { ByoAiConfig } from '@/state/aiKeyStore'
import type { StoredAnalysisSummary, StoredFinding, StoredGlossaryTerm } from '@/state/chatStore'
import { callByoAi, MAX_TOOL_ROUNDS } from './aiClient'
import { collectGlossaryTerms, writeGroundedAnswer } from './grounded'
import { buildEvidencePacket } from './queryRouter'
import { evaluateAllDomains } from './rules'
import { buildBrowserLedger } from './synthesis'

export interface BrowserReportPayload {
  lagna: { sign: string; degree_in_sign: number }
  moon: { sign: string; nakshatra?: string | null; house_from_lagna?: number }
  sun: { sign: string; house_from_lagna?: number }
  badhaka_sign: string
  badhaka_lord: string
  pending_mercury_nature: boolean
  bhava_chalit_cusp_warnings: { planet: string; sign: string; degree_in_sign: number; note: string }[]
  unstable_varga_placements: Record<string, Record<string, string[]>>
  timing: {
    mahadasha?: { lord: string; start?: string; end?: string } | null
    antardasha?: { lord: string; start?: string; end?: string } | null
    pratyantardasha?: { lord: string; start?: string; end?: string } | null
    saturn_phase?: string | null
    chain_promise?: { score: number; effect: number; fromMain?: number | null } | null
  }
  confirmation: Record<string, {
    frames_checked: string[]
    houses: number[]
    house_lords: string[]
    supporting: string[]
    contradicting: string[]
    status_tags: string[]
    unstable_vargas: string[]
  }>
  domains: Record<string, StoredFinding[]>
  disclaimer: string
}

async function loadChartAndLedger(birth: BirthInput, settings: Settings) {
  const [{ chart, dashas }, { yogas, promise }] = await Promise.all([
    runEngine((e) => e.chart(birth, settings)),
    runEngine((e) => e.yogas(birth, settings)),
  ])
  const ledger = buildBrowserLedger(chart, dashas, { yogas, promise })
  return { chart, dashas, ledger }
}

export async function buildBrowserReport(birth: BirthInput, settings: Settings): Promise<BrowserReportPayload> {
  const { ledger } = await loadChartAndLedger(birth, settings)
  const domains = evaluateAllDomains(ledger)
  return {
    lagna: { sign: ledger.lagna.sign, degree_in_sign: ledger.lagna.degree_in_sign },
    moon: {
      sign: ledger.planets.Moon.sign,
      nakshatra: ledger.planets.Moon.nakshatra,
      house_from_lagna: ledger.planets.Moon.house_from_lagna,
    },
    sun: { sign: ledger.planets.Sun.sign, house_from_lagna: ledger.planets.Sun.house_from_lagna },
    badhaka_sign: ledger.badhaka_sign,
    badhaka_lord: ledger.badhaka_lord,
    pending_mercury_nature: false,
    bhava_chalit_cusp_warnings: ledger.bhava_chalit_cusp_warnings,
    unstable_varga_placements: {},
    timing: {
      mahadasha: ledger.timing.mahadasha,
      antardasha: ledger.timing.antardasha,
      pratyantardasha: ledger.timing.pratyantardasha,
      saturn_phase: ledger.timing.saturn_phase,
      chain_promise: ledger.timing.chain_promise,
    },
    confirmation: ledger.confirmation,
    domains,
    disclaimer: 'Traditional Parashari indications are for self-reflection and learning — not guaranteed predictions or medical, legal, financial, or psychiatric advice.',
  }
}

export interface BrowserChatResult {
  answer: string
  mode: 'model' | 'grounded'
  aiRequested: boolean
  aiError?: string
  findings: StoredFinding[]
  analysis: StoredAnalysisSummary
  sensitivityWarnings: string[]
  glossaryTerms: StoredGlossaryTerm[]
  citations: { label: string; detail: string }[]
}

export async function answerBrowserChat(
  birth: BirthInput,
  settings: Settings,
  message: string,
  history: { role: 'user' | 'assistant'; content: string }[],
  modePreference: 'traditional' | 'coaching',
  useAi: boolean,
  byoConfig: ByoAiConfig,
): Promise<BrowserChatResult> {
  const { chart, dashas, ledger } = await loadChartAndLedger(birth, settings)
  const packet = buildEvidencePacket(message, ledger)
  const grounded = writeGroundedAnswer(packet, modePreference)

  let aiText: string | null = null
  let aiError: string | undefined
  let toolTrace: { round: number; tool: string; args: Record<string, unknown>; ok: boolean; error?: string }[] = []

  if (useAi) {
    const res = await callByoAi(byoConfig, message, history, modePreference, packet, chart, dashas, ledger)
    aiText = res.text
    aiError = res.error ?? undefined
    toolTrace = res.toolTrace
  }

  const finalAnswer = aiText || grounded
  const citations = [
    { label: 'Lagna', detail: `${ledger.lagna.sign} ${ledger.lagna.degree_in_sign}°` },
    { label: 'Moon', detail: `${ledger.planets.Moon.sign}${ledger.planets.Moon.nakshatra ? ` · ${ledger.planets.Moon.nakshatra}` : ''} (house ${ledger.planets.Moon.house_from_lagna})` },
    { label: 'Active Dasha', detail: `${ledger.timing.mahadasha?.lord ?? '—'} / ${ledger.timing.antardasha?.lord ?? '—'}` },
  ]

  return {
    answer: finalAnswer,
    mode: aiText ? 'model' : 'grounded',
    aiRequested: useAi,
    aiError,
    findings: packet.findings,
    analysis: {
      intents: packet.intents,
      entities: packet.entities,
      domains: packet.domains,
      focused_planets: packet.focused_planets.map((p) => p.planet),
      focused_houses: packet.focused_houses.map((h) => h.house),
      rag_hit_count: packet.rag_hits.length,
      ai_packet_chars: JSON.stringify(packet).length,
      tool_rounds_used: toolTrace.reduce((m, t) => Math.max(m, t.round), 0),
      max_tool_rounds: MAX_TOOL_ROUNDS,
      tool_trace: toolTrace,
    },
    sensitivityWarnings: packet.sensitivity_warnings,
    glossaryTerms: collectGlossaryTerms(finalAnswer),
    citations,
  }
}
