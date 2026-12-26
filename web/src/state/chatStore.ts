// Browser-only localStorage persistence for Chat history and saved Guidance Report snapshots.
// Python backend remains completely stateless.
// SPDX-License-Identifier: AGPL-3.0-or-later

export interface StoredFinding {
  rule_id: string
  domain: string
  title: string
  polarity: string
  traditional_text: string
  coaching_text: string
  source: string
  status_tags: string[]
  supporting_factors: string[]
  contradicting_factors: string[]
  depends_on_varga: string[]
}

export interface StoredGlossaryTerm {
  term: string
  definition: string
}

export interface StoredAnalysisSummary {
  intents: string[]
  entities: {
    planets: string[]
    houses: number[]
    signs: string[]
    vargas: string[]
    nakshatras: string[]
    yogas: string[]
  }
  domains: string[]
  focused_planets: string[]
  focused_houses: number[]
  rag_hit_count: number
  ai_packet_chars: number
  tool_rounds_used?: number
  max_tool_rounds?: number
  tool_trace?: { round: number; tool: string; args: Record<string, unknown>; ok: boolean; error?: string }[]
}

export interface StoredChatTurn {
  role: 'user' | 'assistant'
  content: string
  findings?: StoredFinding[]
  analysis?: StoredAnalysisSummary
  sensitivityWarnings?: string[]
  glossaryTerms?: StoredGlossaryTerm[]
  citations?: { label: string; detail: string }[]
  mode?: string
  engine?: 'wasm' | 'python'
  aiRequested?: boolean
  aiError?: string
  timestamp?: string
}

export type DevEngineMode = 'wasm' | 'python'
const DEV_ENGINE_KEY = 'jimmy.dev.engine'

export function getDevEngineMode(): DevEngineMode {
  if (!import.meta.env.DEV) return 'wasm'
  try {
    return localStorage.getItem(DEV_ENGINE_KEY) === 'python' ? 'python' : 'wasm'
  } catch {
    return 'wasm'
  }
}

export function setDevEngineMode(mode: DevEngineMode): void {
  if (!import.meta.env.DEV) return
  try {
    localStorage.setItem(DEV_ENGINE_KEY, mode)
  } catch {
    // ignore
  }
}

export interface SavedSnapshot {
  id: string
  savedAt: string
  profileId: string
  modePreference: 'traditional' | 'coaching'
  summary: string
  report: unknown
}

const CHAT_PREFIX = 'jimmy.chat.'
const SNAP_PREFIX = 'jimmy.snapshots.'

export function loadChatHistory(profileId: string): StoredChatTurn[] {
  try {
    const raw = localStorage.getItem(`${CHAT_PREFIX}${profileId}`)
    if (!raw) return []
    const parsed = JSON.parse(raw)
    return Array.isArray(parsed) ? parsed : []
  } catch {
    return []
  }
}

export function saveChatHistory(profileId: string, turns: StoredChatTurn[]): void {
  try {
    localStorage.setItem(`${CHAT_PREFIX}${profileId}`, JSON.stringify(turns.slice(-60)))
  } catch {
    // Ignore storage quota errors gracefully.
  }
}

export function clearChatHistory(profileId: string): void {
  try {
    localStorage.removeItem(`${CHAT_PREFIX}${profileId}`)
  } catch {
    // ignore
  }
}

export function loadSnapshots(profileId: string): SavedSnapshot[] {
  try {
    const raw = localStorage.getItem(`${SNAP_PREFIX}${profileId}`)
    if (!raw) return []
    const parsed = JSON.parse(raw)
    return Array.isArray(parsed) ? parsed : []
  } catch {
    return []
  }
}

export function saveSnapshot(profileId: string, snapshot: SavedSnapshot): SavedSnapshot[] {
  const existing = loadSnapshots(profileId)
  const next = [snapshot, ...existing].slice(0, 12)
  try {
    localStorage.setItem(`${SNAP_PREFIX}${profileId}`, JSON.stringify(next))
  } catch {
    // ignore
  }
  return next
}

export function downloadJsonFile(filename: string, payload: unknown): void {
  const blob = new Blob([JSON.stringify(payload, null, 2)], { type: 'application/json' })
  const url = URL.createObjectURL(blob)
  const a = document.createElement('a')
  a.href = url
  a.download = filename
  a.click()
  URL.revokeObjectURL(url)
}
