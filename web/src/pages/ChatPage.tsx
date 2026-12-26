// Grounded dual-mode Jyotish & coaching chat with localStorage persistence and trust badges.
// SPDX-License-Identifier: AGPL-3.0-or-later
import { BookOpen, Download, MessageCircle, Send, Trash2 } from 'lucide-react'
import { useEffect, useMemo, useState, type FormEvent } from 'react'
import type { RouteComponentProps } from 'wouter'
import { useT } from '@/i18n'
import { pageTitle, useDocumentTitle } from '@/lib/documentTitle'
import { answerBrowserChat } from '@/guidance'
import { useByoAiConfig } from '@/state/aiKeyStore'
import {
  clearChatHistory,
  downloadJsonFile,
  getDevEngineMode,
  loadChatHistory,
  saveChatHistory,
  setDevEngineMode,
  type DevEngineMode,
  type StoredChatTurn,
} from '@/state/chatStore'
import { profileName, useProfile } from '@/state/profiles'
import { calcSettings, useSettings } from '@/state/settings'
import { Button } from '@/ui/components/Button'
import { Callout } from '@/ui/components/Callout'
import { Card } from '@/ui/components/Card'
import { SectionHeader } from '@/ui/components/SectionHeader'
import { AiToggle } from '@/ui/chat/AiToggle'
import { ByoKeyCard } from '@/ui/chat/ByoKeyCard'
import { ChatMarkdown } from '@/ui/chat/ChatMarkdown'
import { GlossaryList } from '@/ui/chat/GlossaryTerm'
import { FindingCard } from '@/ui/chat/TrustBadges'
import { ForecastDisclaimer, ProfileMissing } from '@/ui/forecast/ForecastStates'
import { Page } from '@/ui/layout/Page'

const STARTERS = ['chat.promptMind', 'chat.promptCareer', 'chat.promptGoal', 'chat.promptStruggle', 'chat.promptWorking'] as const

export default function ChatPage({ params }: RouteComponentProps<{ id: string }>) {
  const { t } = useT()
  const profile = useProfile(params.id)
  const settings = useSettings()
  const byoAi = useByoAiConfig()
  const name = profile ? profileName(profile) : ''
  useDocumentTitle(pageTitle(t('nav.chat'), name || undefined))
  const [draft, setDraft] = useState('')
  const [turns, setTurns] = useState<StoredChatTurn[]>(() => (profile ? loadChatHistory(profile.id) : []))
  const [modePreference, setModePreference] = useState<'coaching' | 'traditional'>('coaching')
  const [devEngine, setDevEngine] = useState<DevEngineMode>(() => getDevEngineMode())
  const [pending, setPending] = useState(false)
  const [error, setError] = useState<string | null>(null)
  const starters = useMemo(() => STARTERS.map((key) => t(key)), [t])

  useEffect(() => {
    if (profile) setTurns(loadChatHistory(profile.id))
  }, [profile?.id])

  useEffect(() => {
    if (profile) saveChatHistory(profile.id, turns)
  }, [profile?.id, turns])

  if (!profile) return <ProfileMissing />
  const birth = profile.birth
  const lastAssistant = [...turns].reverse().find((turn) => turn.role === 'assistant')

  async function ask(question: string) {
    const message = question.trim()
    if (!message || pending) return
    setPending(true)
    setError(null)
    setDraft('')
    const historyPayload = turns.slice(-8).map((turn) => ({ role: turn.role, content: turn.content }))
    setTurns((prev) => [...prev, { role: 'user', content: message, timestamp: new Date().toISOString() }])
    try {
      const activeEngine: DevEngineMode = import.meta.env.DEV ? devEngine : 'wasm'
      if (import.meta.env.DEV && activeEngine === 'python') {
        const response = await fetch('/api/chat', {
          method: 'POST',
          headers: { 'Content-Type': 'application/json' },
          body: JSON.stringify({
            birth,
            settings: calcSettings(settings),
            message,
            history: historyPayload,
            use_ai: settings.aiEnabled,
            mode_preference: modePreference,
          }),
        })
        const data = (await response.json()) as {
          answer: string
          mode?: string
          ai_requested?: boolean
          ai_error?: string | null
          findings?: StoredChatTurn['findings']
          analysis?: StoredChatTurn['analysis']
          sensitivity_warnings?: string[]
          glossary_terms?: StoredChatTurn['glossaryTerms']
          citations?: StoredChatTurn['citations']
          detail?: string
        }
        if (!response.ok) throw new Error(data.detail || t('chat.error'))
        setTurns((prev) => [
          ...prev,
          {
            role: 'assistant',
            content: data.answer,
            findings: data.findings ?? [],
            analysis: data.analysis,
            sensitivityWarnings: data.sensitivity_warnings ?? [],
            glossaryTerms: data.glossary_terms ?? [],
            citations: data.citations ?? [],
            mode: data.mode ?? 'grounded',
            engine: 'python',
            aiRequested: data.ai_requested,
            aiError: data.ai_error ?? undefined,
            timestamp: new Date().toISOString(),
          },
        ])
      } else {
        const data = await answerBrowserChat(
          birth,
          calcSettings(settings),
          message,
          historyPayload,
          modePreference,
          settings.aiEnabled,
          byoAi,
        )
        setTurns((prev) => [
          ...prev,
          {
            role: 'assistant',
            content: data.answer,
            findings: data.findings,
            analysis: data.analysis,
            sensitivityWarnings: data.sensitivityWarnings,
            glossaryTerms: data.glossaryTerms,
            citations: data.citations,
            mode: data.mode,
            engine: 'wasm',
            aiRequested: data.aiRequested,
            aiError: data.aiError,
            timestamp: new Date().toISOString(),
          },
        ])
      }
    } catch (err) {
      setError(err instanceof Error ? err.message : t('chat.error'))
    } finally {
      setPending(false)
    }
  }

  function onSubmit(event: FormEvent) {
    event.preventDefault()
    void ask(draft)
  }

  function onClear() {
    if (!profile) return
    clearChatHistory(profile.id)
    setTurns([])
  }

  return (
    <Page>
      <SectionHeader
        level={1}
        eyebrow={t('nav.chat')}
        title={t('chat.title')}
        description={t('chat.lead')}
      />
      <Callout className="mt-5">
        Runs 100% locally in your browser (zero server required). Birth details stay on this device; optional AI calls your chosen provider directly over HTTPS using your own key.
      </Callout>

      <div className="mt-4">
        <ByoKeyCard />
      </div>

      <div className="mt-5 flex flex-wrap items-center justify-between gap-4">
        <div className="space-y-2">
          <p className="text-sm font-medium">{t('chat.ai')}</p>
          <AiToggle />
          <p className="text-sm text-[var(--text-muted)]">{settings.aiEnabled ? t('chat.aiOnNote') : t('chat.aiOffNote')}</p>
        </div>
        <div className="flex flex-wrap items-center gap-2">
          {import.meta.env.DEV && (
            <div className="inline-flex items-center rounded-xl border border-dashed border-[var(--accent)]/50 bg-[var(--surface-2)] p-1" title="Visible only in local dev">
              <Button
                size="sm"
                variant={devEngine === 'wasm' ? 'primary' : 'ghost'}
                onClick={() => { setDevEngine('wasm'); setDevEngineMode('wasm') }}
              >
                WASM
              </Button>
              <Button
                size="sm"
                variant={devEngine === 'python' ? 'primary' : 'ghost'}
                onClick={() => { setDevEngine('python'); setDevEngineMode('python') }}
              >
                Python API
              </Button>
            </div>
          )}
          <div className="inline-flex rounded-xl border border-[var(--surface-border)] bg-[var(--surface-2)] p-1">
            <Button size="sm" variant={modePreference === 'coaching' ? 'primary' : 'ghost'} onClick={() => setModePreference('coaching')}>
              Coaching
            </Button>
            <Button size="sm" variant={modePreference === 'traditional' ? 'primary' : 'ghost'} onClick={() => setModePreference('traditional')}>
              Traditional
            </Button>
          </div>
          <Button size="sm" variant="secondary" asChild>
            <a href={`#/p/${profile.id}/guidance`}>
              <BookOpen aria-hidden className="size-4" />
              Guidance Report
            </a>
          </Button>
        </div>
      </div>

      <div className="mt-5 flex flex-wrap gap-2">
        {starters.map((prompt) => (
          <Button key={prompt} variant="secondary" size="sm" onClick={() => void ask(prompt)} disabled={pending}>
            {prompt}
          </Button>
        ))}
      </div>

      <Card className="mt-6 space-y-4">
        <div className="flex flex-wrap items-center justify-between gap-2 text-sm text-[var(--text-muted)]">
          <div className="flex items-center gap-2">
            <MessageCircle aria-hidden className="size-4" />
            {t('chat.forProfile', { name })}
          </div>
          <div className="flex items-center gap-2">
            {lastAssistant?.mode && (
              <span>{lastAssistant.mode === 'model' ? t('chat.modeModel') : t('chat.modeGrounded')}</span>
            )}
            <Button
              size="sm"
              variant="ghost"
              disabled={turns.length === 0}
              onClick={() => downloadJsonFile(`jimmy-chat-${name || profile.id}.json`, turns)}
            >
              <Download aria-hidden className="size-4" />
              Export
            </Button>
            <Button size="sm" variant="ghost" disabled={turns.length === 0} onClick={onClear}>
              <Trash2 aria-hidden className="size-4" />
              Clear
            </Button>
          </div>
        </div>

        <div className="space-y-3" data-testid="chat-log">
          {turns.length === 0 && <p className="text-[var(--text-muted)]">{t('chat.empty')}</p>}
          {turns.map((turn, index) => (
            <div
              key={`${turn.role}-${index}`}
              className={turn.role === 'user' ? 'ml-8 rounded-2xl bg-[var(--selected-bg)] px-4 py-3' : 'mr-8 space-y-3 rounded-2xl bg-[var(--surface-2)] px-4 py-3'}
            >
              {turn.role === 'assistant' ? (
                <>
                  <div className="flex flex-wrap items-center gap-2">
                    <span
                      className={
                        turn.mode === 'model'
                          ? 'inline-flex items-center rounded-full border border-emerald-500/30 bg-emerald-500/15 px-2.5 py-0.5 text-xs font-medium text-emerald-700 dark:text-emerald-300'
                          : turn.aiRequested
                            ? 'inline-flex items-center rounded-full border border-amber-500/30 bg-amber-500/15 px-2.5 py-0.5 text-xs font-medium text-amber-800 dark:text-amber-300'
                            : 'inline-flex items-center rounded-full border border-[var(--surface-border)] bg-[var(--surface-1)] px-2.5 py-0.5 text-xs font-medium text-[var(--text-muted)]'
                      }
                    >
                      {turn.mode === 'model'
                        ? 'AI · model'
                        : turn.aiRequested
                          ? 'Grounded · AI fallback'
                          : 'Grounded · no AI'}
                    </span>
                    {import.meta.env.DEV && (
                      <span className="inline-flex items-center rounded-full border border-dashed border-[var(--surface-border)] bg-[var(--surface-1)] px-2.5 py-0.5 text-xs font-medium text-[var(--text-muted)]">
                        Engine: {turn.engine === 'python' ? 'Python API' : 'WASM'}
                      </span>
                    )}
                  </div>
                  {turn.aiError && (
                    <Callout tone="warning" title="AI fallback reason">
                      <p className="text-xs">{turn.aiError}</p>
                    </Callout>
                  )}
                  <ChatMarkdown text={turn.content} />
                  {turn.analysis && (
                    <details className="rounded-xl border border-[var(--surface-border)] bg-[var(--surface-1)] px-3 py-2">
                      <summary className="cursor-pointer text-xs font-medium text-[var(--text-muted)]">
                        What was analyzed ({turn.analysis.intents.join(', ')})
                      </summary>
                      <div className="mt-2 grid gap-2 text-xs sm:grid-cols-2">
                        <div>
                          <span className="font-semibold">Planets inspected:</span>{' '}
                          {turn.analysis.focused_planets.join(', ') || 'none'}
                        </div>
                        <div>
                          <span className="font-semibold">Houses inspected:</span>{' '}
                          {turn.analysis.focused_houses.join(', ') || 'none'}
                        </div>
                        <div>
                          <span className="font-semibold">Domains:</span>{' '}
                          {turn.analysis.domains.join(', ') || 'none'}
                        </div>
                        <div>
                          <span className="font-semibold">Packet size:</span>{' '}
                          {turn.analysis.ai_packet_chars.toLocaleString()} chars · RAG hits: {turn.analysis.rag_hit_count}
                        </div>
                        {turn.analysis.entities.vargas.length > 0 && (
                          <div>
                            <span className="font-semibold">Vargas named:</span>{' '}
                            {turn.analysis.entities.vargas.join(', ')}
                          </div>
                        )}
                        {turn.analysis.entities.yogas.length > 0 && (
                          <div>
                            <span className="font-semibold">Yogas matched:</span>{' '}
                            {turn.analysis.entities.yogas.join(', ')}
                          </div>
                        )}
                        {turn.analysis.tool_trace && turn.analysis.tool_trace.length > 0 && (
                          <div className="sm:col-span-2">
                            <span className="font-semibold">
                              Follow-up MCP calls ({turn.analysis.tool_rounds_used ?? 0}/{turn.analysis.max_tool_rounds ?? 3} rounds):
                            </span>
                            <ul className="mt-1 list-disc space-y-0.5 pl-4 text-[var(--text-muted)]">
                              {turn.analysis.tool_trace.map((step, i) => (
                                <li key={`${step.round}-${step.tool}-${i}`}>
                                  R{step.round}: <code>{step.tool}</code>({JSON.stringify(step.args)})
                                  {!step.ok && step.error ? ` — error: ${step.error}` : ''}
                                </li>
                              ))}
                            </ul>
                          </div>
                        )}
                      </div>
                    </details>
                  )}
                  {turn.sensitivityWarnings && turn.sensitivityWarnings.length > 0 && (
                    <Callout tone="warning" title="Birth-time & cusp notes">
                      <ul className="list-disc space-y-1 pl-4 text-xs">
                        {turn.sensitivityWarnings.map((w) => (
                          <li key={w}>{w}</li>
                        ))}
                      </ul>
                    </Callout>
                  )}
                  {turn.findings && turn.findings.length > 0 && (
                    <details className="rounded-xl border border-[var(--surface-border)] bg-[var(--surface-1)] px-3 py-2">
                      <summary className="cursor-pointer text-sm font-medium">
                        Evidence & Conflicts ({turn.findings.length} rules matched)
                      </summary>
                      <div className="mt-3 space-y-3">
                        {turn.findings.map((finding) => (
                          <FindingCard key={finding.rule_id} finding={finding} modePreference={modePreference} />
                        ))}
                      </div>
                    </details>
                  )}
                  {turn.glossaryTerms && turn.glossaryTerms.length > 0 && (
                    <GlossaryList terms={turn.glossaryTerms} />
                  )}
                </>
              ) : (
                <p className="whitespace-pre-wrap text-[0.95rem] leading-relaxed">{turn.content}</p>
              )}
            </div>
          ))}
        </div>

        {lastAssistant?.citations && lastAssistant.citations.length > 0 && (
          <details className="rounded-xl border border-[var(--surface-border)] px-4 py-3">
            <summary className="cursor-pointer font-medium">{t('chat.basedOn')}</summary>
            <ul className="mt-2 list-disc space-y-1 pl-5 text-sm text-[var(--text-muted)]">
              {lastAssistant.citations.map((row) => (
                <li key={`${row.label}-${row.detail}`}>{row.label}: {row.detail}</li>
              ))}
            </ul>
          </details>
        )}

        {error && <Callout tone="warning">{error}</Callout>}
        <form className="flex flex-col gap-3 sm:flex-row" onSubmit={onSubmit}>
          <label className="sr-only" htmlFor="chat-input">{t('chat.input')}</label>
          <textarea
            id="chat-input"
            value={draft}
            onChange={(event) => setDraft(event.target.value)}
            placeholder={t('chat.placeholder')}
            rows={3}
            className="min-h-24 flex-1 rounded-2xl border border-[var(--surface-border)] bg-[var(--surface-2)] px-4 py-3 text-[var(--text)] outline-none focus:border-[var(--accent)]"
          />
          <Button type="submit" disabled={pending || !draft.trim()} className="sm:self-end">
            <Send aria-hidden className="size-4" />
            {pending ? t('chat.sending') : t('chat.send')}
          </Button>
        </form>
      </Card>

      <div className="mt-6">
        <ForecastDisclaimer />
      </div>
    </Page>
  )
}
