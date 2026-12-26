// Direct browser BYO-key OpenAI-compatible AI client with a strict 3-round tool budget
// and forced final synthesis. Calls the user's chosen provider directly over HTTPS.
// SPDX-License-Identifier: AGPL-3.0-or-later
import type { Chart, DashaPeriod, Planet } from '@/engine/types'
import { PLANETS } from '@/engine/types'
import type { ByoAiConfig } from '@/state/aiKeyStore'
import { searchClassicalTexts } from './rag'
import { houseDetail, planetDetail, type EvidencePacket } from './queryRouter'
import { SIGN_NAMES, type BrowserLedger } from './synthesis'

export const MAX_TOOL_ROUNDS = 3

const SYSTEM_PROMPT = `You are JimmyAstroApp, a Classical Parashari Jyotish interpreter and grounded coach.
Rules:
1. You have up to 3 tool rounds. Use parallel tool calls when you need multiple facts (get_planet_analysis, get_house_analysis, get_varga_chart, get_dasha_timeline, get_ashtakavarga, get_yoga_details, lookup_classical_text).
2. Never invent planets, degrees, dashas, transits, or yogas. Ground every major claim in computed evidence.
3. Honour explicit status tags (converging, mixed, conflicting, cancelled, pending_tie, time_sensitive). Show supporting vs. contradicting factors.
4. Use transliterated Sanskrit terms accurately with brief plain-English phrasing.
5. No fear language, no clinical diagnosis, no guaranteed event predictions.
6. Write clean Markdown with short headings and bullet lists.`

const BROWSER_TOOLS = [
  {
    type: 'function',
    function: {
      name: 'get_planet_analysis',
      description: 'Deep 7-layer analysis of one planet with classical 108/144 notes.',
      parameters: { type: 'object', properties: { planet: { type: 'string', enum: [...PLANETS] } }, required: ['planet'] },
    },
  },
  {
    type: 'function',
    function: {
      name: 'get_house_analysis',
      description: 'House occupants, SAV bindus, lord full profile, and BPHS ch. 24 note.',
      parameters: { type: 'object', properties: { house: { type: 'integer', minimum: 1, maximum: 12 } }, required: ['house'] },
    },
  },
  {
    type: 'function',
    function: {
      name: 'get_varga_chart',
      description: 'Signs of any divisional chart (D1, D2, D9, D10, D20, D24, D27, etc.).',
      parameters: { type: 'object', properties: { varga: { type: 'string' } }, required: ['varga'] },
    },
  },
  {
    type: 'function',
    function: {
      name: 'get_dasha_timeline',
      description: 'Upcoming Vimshottari Mahadasha and Antardasha periods.',
      parameters: { type: 'object', properties: { years_ahead: { type: 'integer', minimum: 1, maximum: 30 } } },
    },
  },
  {
    type: 'function',
    function: {
      name: 'get_ashtakavarga',
      description: 'Sarvashtakavarga (SAV) bindus by sign and house.',
      parameters: { type: 'object', properties: {} },
    },
  },
  {
    type: 'function',
    function: {
      name: 'get_yoga_details',
      description: 'Matched classical yogas filtered optionally by name or category.',
      parameters: { type: 'object', properties: { name: { type: 'string' }, category: { type: 'string' } } },
    },
  },
  {
    type: 'function',
    function: {
      name: 'lookup_classical_text',
      description: 'BM25 search across curated Classical Parashari packs (BPHS, Phaladeepika, Laghu Parashari, yoga cancellations, D2-D27).',
      parameters: { type: 'object', properties: { query: { type: 'string' } }, required: ['query'] },
    },
  },
]

function jdToIso(jd: number): string {
  return new Date((jd - 2440587.5) * 86400000).toISOString().slice(0, 10)
}

function runBrowserTool(
  name: string,
  args: Record<string, unknown>,
  chart: Chart,
  dashas: readonly DashaPeriod[],
  ledger: BrowserLedger,
): unknown {
  if (name === 'get_planet_analysis') {
    const p = String(args.planet ?? 'Moon') as Planet
    if (!PLANETS.includes(p)) return { error: `Unknown planet: ${p}` }
    return planetDetail(p, ledger)
  }
  if (name === 'get_house_analysis') {
    const h = Math.max(1, Math.min(12, Math.floor(Number(args.house ?? 1))))
    const hd = houseDetail(h, ledger)
    return { ...hd, lord_analysis: planetDetail(hd.lord, ledger) }
  }
  if (name === 'get_varga_chart') {
    const raw = String(args.varga ?? 'D9').toUpperCase().replace(/^D/, '')
    const num = Number(raw)
    const table = chart.vargas[num]
    if (!table) return { error: `Unsupported varga: D${raw}` }
    const signs: Record<string, string> = {}
    for (const [body, s] of Object.entries(table)) signs[body] = SIGN_NAMES[s]!
    return { varga: `D${num}`, ascendant: signs.Asc, signs }
  }
  if (name === 'get_dasha_timeline') {
    const years = Math.max(1, Math.min(30, Number(args.years_ahead ?? 5)))
    const nowJd = Date.now() / 86400000 + 2440587.5
    const endJd = nowJd + years * 365.25
    const periods: { mahadasha: string; antardasha: string; start: string; end: string }[] = []
    for (const md of dashas) {
      if (md.endJd <= nowJd || md.startJd >= endJd) continue
      for (const ad of md.children ?? []) {
        if (ad.endJd <= nowJd || ad.startJd >= endJd) continue
        periods.push({ mahadasha: md.lord, antardasha: ad.lord, start: jdToIso(ad.startJd), end: jdToIso(ad.endJd) })
      }
    }
    return { periods: periods.slice(0, 40) }
  }
  if (name === 'get_ashtakavarga') {
    const byHouse: Record<string, number> = {}
    for (let h = 1; h <= 12; h++) {
      byHouse[String(h)] = ledger.sav_by_sign[SIGN_NAMES[(ledger.lagna.sign_index + h - 1) % 12]!] ?? 0
    }
    return { sav_by_sign: ledger.sav_by_sign, sav_by_house: byHouse }
  }
  if (name === 'get_yoga_details') {
    const nameNeedle = String(args.name ?? '').toLowerCase()
    const catNeedle = String(args.category ?? '').toLowerCase()
    const hits = ledger.met_yogas.filter(
      (y) => (!nameNeedle || y.name.toLowerCase().includes(nameNeedle)) && (!catNeedle || y.category.toLowerCase() === catNeedle),
    )
    return { count: hits.length, yogas: hits.slice(0, 20) }
  }
  if (name === 'lookup_classical_text') {
    return { hits: searchClassicalTexts(String(args.query ?? ''), 5) }
  }
  return { error: `Unknown tool: ${name}` }
}

export interface BrowserAiResult {
  text: string | null
  error: string | null
  toolTrace: { round: number; tool: string; args: Record<string, unknown>; ok: boolean; error?: string }[]
}

export async function callByoAi(
  cfg: ByoAiConfig,
  message: string,
  history: { role: 'user' | 'assistant'; content: string }[],
  modePreference: 'traditional' | 'coaching',
  packet: EvidencePacket,
  chart: Chart,
  dashas: readonly DashaPeriod[],
  ledger: BrowserLedger,
): Promise<BrowserAiResult> {
  const key = cfg.apiKey.trim()
  const base = cfg.baseUrl.trim().replace(/\/+$/, '')
  const model = cfg.model.trim()
  if (!key) return { text: null, error: 'No BYO API key entered. Open "Bring Your Own AI Key" to add yours.', toolTrace: [] }

  const toolTrace: BrowserAiResult['toolTrace'] = []
  const messages: Record<string, unknown>[] = [
    { role: 'system', content: `${SYSTEM_PROMPT}\nPreferred tone: ${modePreference}.` },
    ...history.slice(-8).map((h) => ({ role: h.role, content: h.content })),
    {
      role: 'user',
      content: `Question: ${message}\n\nTargeted Evidence Packet:\n${JSON.stringify(packet).slice(0, 24000)}`,
    },
  ]

  const headers = { Authorization: `Bearer ${key}`, 'Content-Type': 'application/json' }
  let useTools = true

  try {
    for (let round = 1; round <= MAX_TOOL_ROUNDS; round++) {
      const payload: Record<string, unknown> = { model, messages, temperature: 0.35 }
      if (useTools) {
        payload.tools = BROWSER_TOOLS
        payload.tool_choice = 'auto'
      }
      let resp = await fetch(`${base}/chat/completions`, { method: 'POST', headers, body: JSON.stringify(payload) })
      if (useTools && round === 1 && (resp.status === 400 || resp.status === 422)) {
        useTools = false
        delete payload.tools
        delete payload.tool_choice
        resp = await fetch(`${base}/chat/completions`, { method: 'POST', headers, body: JSON.stringify(payload) })
      }
      if (!resp.ok) {
        const errText = await resp.text()
        return { text: null, error: `AI HTTP ${resp.status} from ${model}: ${errText.slice(0, 180)}`, toolTrace }
      }
      const data = (await resp.json()) as { choices?: { message?: Record<string, unknown> }[] }
      const choice = data.choices?.[0]?.message
      const toolCalls = (choice?.tool_calls as { id: string; function: { name: string; arguments?: string } }[] | undefined) ?? []
      if (!toolCalls.length) {
        const content = typeof choice?.content === 'string' ? choice.content : ''
        return content
          ? { text: content, error: null, toolTrace }
          : { text: null, error: `Model '${model}' returned an empty reply.`, toolTrace }
      }
      messages.push(choice!)
      for (const tc of toolCalls) {
        let args: Record<string, unknown> = {}
        try { args = JSON.parse(tc.function.arguments || '{}') as Record<string, unknown> } catch { args = {} }
        try {
          const out = runBrowserTool(tc.function.name, args, chart, dashas, ledger)
          toolTrace.push({ round, tool: tc.function.name, args, ok: true })
          messages.push({ role: 'tool', tool_call_id: tc.id, content: JSON.stringify(out).slice(0, 12000) })
        } catch (err) {
          const msg = err instanceof Error ? err.message : String(err)
          toolTrace.push({ round, tool: tc.function.name, args, ok: false, error: msg })
          messages.push({ role: 'tool', tool_call_id: tc.id, content: JSON.stringify({ error: msg }) })
        }
      }
    }

    // Forced final synthesis after max rounds
    messages.push({ role: 'user', content: 'You have reached the 3-round tool limit. Provide your final Markdown answer using all evidence gathered above.' })
    const finalPayload: Record<string, unknown> = { model, messages, temperature: 0.35, tool_choice: 'none' }
    let finalResp = await fetch(`${base}/chat/completions`, { method: 'POST', headers, body: JSON.stringify(finalPayload) })
    if (finalResp.status === 400 || finalResp.status === 422) {
      delete finalPayload.tool_choice
      finalResp = await fetch(`${base}/chat/completions`, { method: 'POST', headers, body: JSON.stringify(finalPayload) })
    }
    if (!finalResp.ok) {
      const errText = await finalResp.text()
      return { text: null, error: `AI HTTP ${finalResp.status} on final synthesis: ${errText.slice(0, 180)}`, toolTrace }
    }
    const finalData = (await finalResp.json()) as { choices?: { message?: { content?: string } }[] }
    const finalContent = finalData.choices?.[0]?.message?.content ?? ''
    return finalContent
      ? { text: finalContent, error: null, toolTrace }
      : { text: null, error: `Model '${model}' returned an empty final synthesis.`, toolTrace }
  } catch (err) {
    return { text: null, error: err instanceof Error ? err.message : 'Network or CORS error calling AI provider.', toolTrace }
  }
}
