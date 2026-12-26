// Clean BYO (Bring Your Own) API key setup card for server-free GitHub Pages AI chat.
// SPDX-License-Identifier: AGPL-3.0-or-later
import { CheckCircle2, Eye, EyeOff, KeyRound, Trash2 } from 'lucide-react'
import { useState } from 'react'
import {
  AI_PROVIDER_PRESETS,
  forgetByoApiKey,
  saveByoAiConfig,
  testByoAiKey,
  useByoAiConfig,
  type AiProviderId,
} from '@/state/aiKeyStore'
import { Button } from '@/ui/components/Button'
import { Callout } from '@/ui/components/Callout'

export function ByoKeyCard() {
  const cfg = useByoAiConfig()
  const [showKey, setShowKey] = useState(false)
  const [testing, setTesting] = useState(false)
  const [status, setStatus] = useState<{ ok: boolean; message: string } | null>(null)
  const preset = AI_PROVIDER_PRESETS.find((p) => p.id === cfg.provider) ?? AI_PROVIDER_PRESETS[0]!

  function onProviderChange(id: AiProviderId) {
    const next = AI_PROVIDER_PRESETS.find((p) => p.id === id)
    if (!next) return
    setStatus(null)
    saveByoAiConfig({ provider: id, baseUrl: next.baseUrl, model: next.defaultModel })
  }

  async function onTest() {
    setTesting(true)
    setStatus(null)
    const res = await testByoAiKey(cfg)
    setStatus(res)
    setTesting(false)
  }

  return (
    <details className="rounded-2xl border border-[var(--surface-border)] bg-[var(--surface-2)] px-4 py-3">
      <summary className="flex cursor-pointer items-center justify-between gap-2 text-sm font-medium">
        <span className="inline-flex items-center gap-2">
          <KeyRound aria-hidden className="size-4" />
          Bring Your Own AI Key (optional — stays in your browser)
        </span>
        <span className="text-xs text-[var(--text-muted)]">
          {cfg.apiKey.trim() ? `Configured · ${cfg.model}` : 'Not set'}
        </span>
      </summary>
      <div className="mt-4 space-y-3 text-sm">
        <p className="text-xs leading-relaxed text-[var(--text-muted)]">
          Your API key is sent <strong>directly from your browser</strong> to your chosen AI provider over HTTPS.
          It is never uploaded to GitHub or any JimmyAstroApp server. By default it lives only in{' '}
          <code>sessionStorage</code> (cleared when you close the tab).
        </p>

        <div className="grid gap-3 sm:grid-cols-2">
          <label className="space-y-1">
            <span className="text-xs font-medium">Provider</span>
            <select
              value={cfg.provider}
              onChange={(e) => onProviderChange(e.target.value as AiProviderId)}
              className="w-full rounded-xl border border-[var(--surface-border)] bg-[var(--surface-1)] px-3 py-2 text-sm outline-none focus:border-[var(--accent)]"
            >
              {AI_PROVIDER_PRESETS.map((p) => (
                <option key={p.id} value={p.id}>{p.label}</option>
              ))}
            </select>
          </label>
          <label className="space-y-1">
            <span className="text-xs font-medium">Model</span>
            <input
              type="text"
              value={cfg.model}
              onChange={(e) => saveByoAiConfig({ model: e.target.value })}
              className="w-full rounded-xl border border-[var(--surface-border)] bg-[var(--surface-1)] px-3 py-2 text-sm outline-none focus:border-[var(--accent)]"
            />
          </label>
        </div>

        <label className="block space-y-1">
          <span className="text-xs font-medium">API Base URL</span>
          <input
            type="url"
            value={cfg.baseUrl}
            onChange={(e) => saveByoAiConfig({ baseUrl: e.target.value })}
            className="w-full rounded-xl border border-[var(--surface-border)] bg-[var(--surface-1)] px-3 py-2 text-sm outline-none focus:border-[var(--accent)]"
          />
        </label>

        <div className="space-y-1">
          <div className="flex items-center justify-between">
            <span className="text-xs font-medium">API Key</span>
            {preset.keyUrl && (
              <a
                href={preset.keyUrl}
                target="_blank"
                rel="noreferrer"
                className="text-xs text-[var(--accent)] underline"
              >
                Get {preset.id === 'gemini' ? 'free Gemini' : preset.label.split(' ')[0]} key
              </a>
            )}
          </div>
          <div className="flex gap-2">
            <input
              type={showKey ? 'text' : 'password'}
              value={cfg.apiKey}
              onChange={(e) => saveByoAiConfig({ apiKey: e.target.value })}
              placeholder="Paste your API key"
              autoComplete="off"
              className="flex-1 rounded-xl border border-[var(--surface-border)] bg-[var(--surface-1)] px-3 py-2 text-sm outline-none focus:border-[var(--accent)]"
            />
            <Button type="button" size="sm" variant="secondary" onClick={() => setShowKey((s) => !s)} aria-label="Toggle key visibility">
              {showKey ? <EyeOff aria-hidden className="size-4" /> : <Eye aria-hidden className="size-4" />}
            </Button>
          </div>
        </div>

        <label className="flex items-center gap-2 text-xs text-[var(--text-muted)]">
          <input
            type="checkbox"
            checked={cfg.rememberOnDevice}
            onChange={(e) => saveByoAiConfig({ rememberOnDevice: e.target.checked })}
          />
          Remember key on this device (saves in <code>localStorage</code> instead of clearing on tab close)
        </label>

        <div className="flex flex-wrap gap-2">
          <Button type="button" size="sm" variant="secondary" onClick={() => void onTest()} disabled={testing || !cfg.apiKey.trim()}>
            <CheckCircle2 aria-hidden className="size-4" />
            {testing ? 'Testing...' : 'Test key'}
          </Button>
          <Button type="button" size="sm" variant="ghost" onClick={() => { forgetByoApiKey(); setStatus(null) }} disabled={!cfg.apiKey.trim()}>
            <Trash2 aria-hidden className="size-4" />
            Forget key
          </Button>
        </div>

        {status && (
          <Callout tone={status.ok ? 'info' : 'warning'}>
            <p className="text-xs">{status.message}</p>
          </Callout>
        )}
      </div>
    </details>
  )
}
