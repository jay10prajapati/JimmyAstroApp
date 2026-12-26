// Secure BYO (Bring Your Own) AI API key store.
// Defaults to sessionStorage (auto-cleared when the tab closes). Users can
// explicitly opt in to remembering on this device (localStorage). The key is
// ONLY sent directly from the user's browser to their chosen AI provider.
// SPDX-License-Identifier: AGPL-3.0-or-later
import { useSyncExternalStore } from 'react'

export type AiProviderId = 'gemini' | 'openai' | 'openrouter' | 'groq' | 'custom'

export interface AiProviderPreset {
  id: AiProviderId
  label: string
  baseUrl: string
  defaultModel: string
  keyUrl: string
  note: string
}

export const AI_PROVIDER_PRESETS: readonly AiProviderPreset[] = [
  {
    id: 'gemini',
    label: 'Google Gemini (Free tier available)',
    baseUrl: 'https://generativelanguage.googleapis.com/v1beta/openai',
    defaultModel: 'gemini-2.5-flash',
    keyUrl: 'https://aistudio.google.com/apikey',
    note: 'Generous free tier. Calls Google AI directly from your browser.',
  },
  {
    id: 'openrouter',
    label: 'OpenRouter',
    baseUrl: 'https://openrouter.ai/api/v1',
    defaultModel: 'google/gemini-2.0-flash-exp:free',
    keyUrl: 'https://openrouter.ai/keys',
    note: 'Access free and paid models through one key.',
  },
  {
    id: 'groq',
    label: 'Groq (Fast free tier)',
    baseUrl: 'https://api.groq.com/openai/v1',
    defaultModel: 'llama-3.3-70b-versatile',
    keyUrl: 'https://console.groq.com/keys',
    note: 'Very fast open-weight inference.',
  },
  {
    id: 'openai',
    label: 'OpenAI',
    baseUrl: 'https://api.openai.com/v1',
    defaultModel: 'gpt-4o-mini',
    keyUrl: 'https://platform.openai.com/api-keys',
    note: 'Standard OpenAI API billing applies to your own account.',
  },
  {
    id: 'custom',
    label: 'Custom OpenAI-compatible URL',
    baseUrl: 'http://localhost:11434/v1',
    defaultModel: 'llama3.2',
    keyUrl: '',
    note: 'Use Ollama, LM Studio, or any OpenAI-compatible endpoint.',
  },
] as const

export interface ByoAiConfig {
  provider: AiProviderId
  baseUrl: string
  model: string
  apiKey: string
  rememberOnDevice: boolean
}

const META_KEY = 'jimmy.ai.meta'
const SECRET_KEY = 'jimmy.ai.key'

const listeners = new Set<() => void>()
const emit = () => listeners.forEach((fn) => fn())

function defaultConfig(): ByoAiConfig {
  const gemini = AI_PROVIDER_PRESETS[0]!
  return {
    provider: gemini.id,
    baseUrl: gemini.baseUrl,
    model: gemini.defaultModel,
    apiKey: '',
    rememberOnDevice: false,
  }
}

export function getByoAiConfig(): ByoAiConfig {
  try {
    const rawMeta = localStorage.getItem(META_KEY)
    const meta = rawMeta ? (JSON.parse(rawMeta) as Partial<ByoAiConfig>) : {}
    const remember = Boolean(meta.rememberOnDevice)
    const apiKey =
      (remember ? localStorage.getItem(SECRET_KEY) : sessionStorage.getItem(SECRET_KEY))
      || sessionStorage.getItem(SECRET_KEY)
      || localStorage.getItem(SECRET_KEY)
      || ''
    const base = defaultConfig()
    return {
      provider: meta.provider ?? base.provider,
      baseUrl: meta.baseUrl ?? base.baseUrl,
      model: meta.model ?? base.model,
      apiKey,
      rememberOnDevice: remember,
    }
  } catch {
    return defaultConfig()
  }
}

let snapshot: ByoAiConfig = getByoAiConfig()

export function saveByoAiConfig(patch: Partial<ByoAiConfig>): ByoAiConfig {
  const next: ByoAiConfig = { ...snapshot, ...patch }
  snapshot = next
  try {
    localStorage.setItem(
      META_KEY,
      JSON.stringify({
        provider: next.provider,
        baseUrl: next.baseUrl.trim(),
        model: next.model.trim(),
        rememberOnDevice: next.rememberOnDevice,
      }),
    )
    if (next.rememberOnDevice) {
      if (next.apiKey.trim()) localStorage.setItem(SECRET_KEY, next.apiKey.trim())
      else localStorage.removeItem(SECRET_KEY)
      sessionStorage.removeItem(SECRET_KEY)
    } else {
      if (next.apiKey.trim()) sessionStorage.setItem(SECRET_KEY, next.apiKey.trim())
      else sessionStorage.removeItem(SECRET_KEY)
      localStorage.removeItem(SECRET_KEY)
    }
  } catch {
    // ignore storage quota / privacy mode failures
  }
  emit()
  return next
}

export function forgetByoApiKey(): void {
  snapshot = { ...snapshot, apiKey: '', rememberOnDevice: false }
  try {
    sessionStorage.removeItem(SECRET_KEY)
    localStorage.removeItem(SECRET_KEY)
    const rawMeta = localStorage.getItem(META_KEY)
    if (rawMeta) {
      const meta = JSON.parse(rawMeta) as Record<string, unknown>
      localStorage.setItem(META_KEY, JSON.stringify({ ...meta, rememberOnDevice: false }))
    }
  } catch {
    // ignore
  }
  emit()
}

export function subscribeByoAi(listener: () => void): () => void {
  listeners.add(listener)
  return () => listeners.delete(listener)
}

export function useByoAiConfig(): ByoAiConfig {
  return useSyncExternalStore(subscribeByoAi, () => snapshot, () => defaultConfig())
}

export async function testByoAiKey(cfg: ByoAiConfig): Promise<{ ok: boolean; message: string }> {
  const key = cfg.apiKey.trim()
  const base = cfg.baseUrl.trim().replace(/\/+$/, '')
  const model = cfg.model.trim()
  if (!key) return { ok: false, message: 'Enter an API key first.' }
  if (!base || !model) return { ok: false, message: 'Base URL and model name are required.' }
  try {
    const resp = await fetch(`${base}/chat/completions`, {
      method: 'POST',
      headers: {
        Authorization: `Bearer ${key}`,
        'Content-Type': 'application/json',
      },
      body: JSON.stringify({
        model,
        messages: [{ role: 'user', content: 'Reply with OK only.' }],
        max_tokens: 8,
      }),
    })
    if (!resp.ok) {
      const text = await resp.text()
      return { ok: false, message: `HTTP ${resp.status}: ${text.slice(0, 180)}` }
    }
    return { ok: true, message: `Connected to ${model} successfully.` }
  } catch (err) {
    return { ok: false, message: err instanceof Error ? err.message : 'Network or CORS error.' }
  }
}
