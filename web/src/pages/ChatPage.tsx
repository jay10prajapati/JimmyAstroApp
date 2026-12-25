// Grounded psychology and career chat. Answers come from computed chart tools.
// SPDX-License-Identifier: AGPL-3.0-or-later
import { MessageCircle, Send } from 'lucide-react'
import { useMemo, useState, type FormEvent } from 'react'
import type { RouteComponentProps } from 'wouter'
import { useT } from '@/i18n'
import { pageTitle, useDocumentTitle } from '@/lib/documentTitle'
import { profileName, useProfile } from '@/state/profiles'
import { calcSettings, useSettings } from '@/state/settings'
import { Button } from '@/ui/components/Button'
import { Callout } from '@/ui/components/Callout'
import { Card } from '@/ui/components/Card'
import { SectionHeader } from '@/ui/components/SectionHeader'
import { AiToggle } from '@/ui/chat/AiToggle'
import { ChatMarkdown } from '@/ui/chat/ChatMarkdown'
import { ForecastDisclaimer, ProfileMissing } from '@/ui/forecast/ForecastStates'
import { Page } from '@/ui/layout/Page'

interface ChatTurn {
  role: 'user' | 'assistant'
  content: string
}

interface ChatResponse {
  answer: string
  citations?: { label: string; detail: string }[]
  tools_used?: string[]
  mode?: string
  detail?: string
}

const STARTERS = ['chat.promptMind', 'chat.promptCareer', 'chat.promptGoal', 'chat.promptStruggle', 'chat.promptWorking'] as const

export default function ChatPage({ params }: RouteComponentProps<{ id: string }>) {
  const { t } = useT()
  const profile = useProfile(params.id)
  const settings = useSettings()
  const name = profile ? profileName(profile) : ''
  useDocumentTitle(pageTitle(t('nav.chat'), name || undefined))
  const [draft, setDraft] = useState('')
  const [turns, setTurns] = useState<ChatTurn[]>([])
  const [pending, setPending] = useState(false)
  const [error, setError] = useState<string | null>(null)
  const [citations, setCitations] = useState<{ label: string; detail: string }[]>([])
  const [answerMode, setAnswerMode] = useState<string | null>(null)
  const starters = useMemo(() => STARTERS.map((key) => t(key)), [t])

  if (!profile) return <ProfileMissing />
  const birth = profile.birth

  async function ask(question: string) {
    const message = question.trim()
    if (!message || pending) return
    setPending(true)
    setError(null)
    setDraft('')
    setTurns((prev) => [...prev, { role: 'user', content: message }])
    try {
      const response = await fetch('/api/chat', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({
          birth,
          settings: calcSettings(settings),
          message,
          history: turns,
          use_ai: settings.aiEnabled,
        }),
      })
      const data = (await response.json()) as ChatResponse
      if (!response.ok) throw new Error(data.detail || t('chat.error'))
      setTurns((prev) => [...prev, { role: 'assistant', content: data.answer }])
      setCitations(data.citations ?? [])
      setAnswerMode(data.mode ?? null)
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

  return (
    <Page>
      <SectionHeader
        level={1}
        eyebrow={t('nav.chat')}
        title={t('chat.title')}
        description={t('chat.lead')}
      />
      <Callout className="mt-5">{t('chat.privacy')}</Callout>
      <div className="mt-5 space-y-2">
        <p className="text-sm font-medium">{t('chat.ai')}</p>
        <AiToggle />
        <p className="text-sm text-[var(--text-muted)]">{settings.aiEnabled ? t('chat.aiOnNote') : t('chat.aiOffNote')}</p>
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
          {answerMode && <span>{answerMode === 'model' ? t('chat.modeModel') : t('chat.modeGrounded')}</span>}
        </div>
        <div className="space-y-3" data-testid="chat-log">
          {turns.length === 0 && <p className="text-[var(--text-muted)]">{t('chat.empty')}</p>}
          {turns.map((turn, index) => (
            <div
              key={`${turn.role}-${index}`}
              className={turn.role === 'user' ? 'ml-8 rounded-2xl bg-[var(--selected-bg)] px-4 py-3' : 'mr-8 rounded-2xl bg-[var(--surface-2)] px-4 py-3'}
            >
              {turn.role === 'assistant'
                ? <ChatMarkdown text={turn.content} />
                : <p className="whitespace-pre-wrap text-[0.95rem] leading-relaxed">{turn.content}</p>}
            </div>
          ))}
        </div>
        {citations.length > 0 && (
          <details className="rounded-xl border border-[var(--surface-border)] px-4 py-3">
            <summary className="cursor-pointer font-medium">{t('chat.basedOn')}</summary>
            <ul className="mt-2 list-disc space-y-1 pl-5 text-sm text-[var(--text-muted)]">
              {citations.map((row) => (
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
            <Send aria-hidden /> {pending ? t('chat.sending') : t('chat.send')}
          </Button>
        </form>
      </Card>
      <div className="mt-6">
        <ForecastDisclaimer />
      </div>
    </Page>
  )
}
