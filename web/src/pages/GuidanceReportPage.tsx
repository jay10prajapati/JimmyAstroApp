// Dual-mode Traditional Jyotish Report & Coaching Guide backed by the 7-Layer Synthesis Ledger.
// SPDX-License-Identifier: AGPL-3.0-or-later
import { Download, RefreshCw, Save } from 'lucide-react'
import { useEffect, useState } from 'react'
import type { RouteComponentProps } from 'wouter'
import { useT } from '@/i18n'
import { pageTitle, useDocumentTitle } from '@/lib/documentTitle'
import {
  downloadJsonFile,
  getDevEngineMode,
  loadSnapshots,
  saveSnapshot,
  setDevEngineMode,
  type DevEngineMode,
  type SavedSnapshot,
} from '@/state/chatStore'
import { buildBrowserReport, type BrowserReportPayload } from '@/guidance'
import { profileName, useProfile } from '@/state/profiles'
import { calcSettings, useSettings } from '@/state/settings'
import { Button } from '@/ui/components/Button'
import { Callout } from '@/ui/components/Callout'
import { Card } from '@/ui/components/Card'
import { SectionHeader } from '@/ui/components/SectionHeader'
import { FindingCard, StatusTagPill } from '@/ui/chat/TrustBadges'
import { ForecastDisclaimer, ProfileMissing } from '@/ui/forecast/ForecastStates'
import { Page } from '@/ui/layout/Page'

const DOMAIN_META: { id: string; label: string }[] = [
  { id: 'core', label: 'Core Chart' },
  { id: 'mind', label: 'Mind & Growth' },
  { id: 'career', label: 'Career & Calling' },
  { id: 'timing', label: 'Timing & Phases' },
  { id: 'relationships', label: 'Relationships' },
  { id: 'wealth_dharma', label: 'Wealth & Dharma' },
]

export default function GuidanceReportPage({ params }: RouteComponentProps<{ id: string }>) {
  const { t } = useT()
  const profile = useProfile(params.id)
  const settings = useSettings()
  const name = profile ? profileName(profile) : ''
  useDocumentTitle(pageTitle('Guidance Report', name || undefined))

  const [mode, setMode] = useState<'traditional' | 'coaching'>('traditional')
  const [devEngine, setDevEngine] = useState<DevEngineMode>(() => getDevEngineMode())
  const [activeDomain, setActiveDomain] = useState<string>('core')
  const [report, setReport] = useState<BrowserReportPayload | null>(null)
  const [loading, setLoading] = useState(false)
  const [error, setError] = useState<string | null>(null)
  const [snapshots, setSnapshots] = useState<SavedSnapshot[]>(() => (profile ? loadSnapshots(profile.id) : []))

  async function fetchReport() {
    if (!profile) return
    setLoading(true)
    setError(null)
    try {
      if (import.meta.env.DEV && devEngine === 'python') {
        const response = await fetch('/api/report', {
          method: 'POST',
          headers: { 'Content-Type': 'application/json' },
          body: JSON.stringify({
            birth: profile.birth,
            settings: calcSettings(settings),
          }),
        })
        const data = (await response.json()) as BrowserReportPayload & { detail?: string }
        if (!response.ok) throw new Error(data.detail || 'Could not compute guidance report via Python API.')
        setReport(data)
      } else {
        const data = await buildBrowserReport(profile.birth, calcSettings(settings))
        setReport(data)
      }
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Could not compute guidance report.')
    } finally {
      setLoading(false)
    }
  }

  useEffect(() => {
    void fetchReport()
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [profile?.id, settings.ayanamsa, settings.node, settings.yearModel, devEngine])

  if (!profile) return <ProfileMissing />

  function handleSaveSnapshot() {
    if (!report || !profile) return
    const next = saveSnapshot(profile.id, {
      id: `${Date.now()}`,
      savedAt: new Date().toISOString(),
      profileId: profile.id,
      modePreference: mode,
      summary: `${report.lagna.sign} Lagna · ${report.moon.sign} Moon (${mode})`,
      report,
    })
    setSnapshots(next)
  }

  const unstableVargas = report ? Object.keys(report.unstable_varga_placements || {}) : []
  const findings = report?.domains?.[activeDomain] ?? []
  const confirmation = report?.confirmation?.[activeDomain]

  return (
    <Page>
      <SectionHeader
        level={1}
        eyebrow="Dual-Mode Guidance"
        title={`Jyotish Guidance Report — ${name}`}
        description="Built from the 7-layer Classical Parashari Synthesis Ledger (D1 Lagna + Chandra Lagna + Topical Varga cross-check)."
      />

      <div className="mt-5 flex flex-wrap items-center justify-between gap-3">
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
          <Button
            size="sm"
            variant={mode === 'traditional' ? 'primary' : 'ghost'}
            onClick={() => setMode('traditional')}
          >
            Traditional Jyotish
          </Button>
          <Button
            size="sm"
            variant={mode === 'coaching' ? 'primary' : 'ghost'}
            onClick={() => setMode('coaching')}
          >
            Self-Reflection Coaching
          </Button>
          </div>
        </div>
        <div className="flex flex-wrap gap-2">
          <Button size="sm" variant="secondary" onClick={() => void fetchReport()} disabled={loading}>
            <RefreshCw aria-hidden className={loading ? 'size-4 animate-spin' : 'size-4'} />
            Refresh
          </Button>
          <Button size="sm" variant="secondary" onClick={handleSaveSnapshot} disabled={!report}>
            <Save aria-hidden className="size-4" />
            Save Snapshot
          </Button>
          <Button
            size="sm"
            variant="secondary"
            disabled={!report}
            onClick={() => report && downloadJsonFile(`jimmy-astro-report-${name || profile.id}.json`, report)}
          >
            <Download aria-hidden className="size-4" />
            Export JSON
          </Button>
        </div>
      </div>

      {error && <Callout tone="warning" className="mt-5">{error}</Callout>}

      {report && (
        <div className="mt-6 space-y-6">
          <Card className="grid gap-4 sm:grid-cols-4">
            <div>
              <p className="text-xs text-[var(--text-muted)]">Lagna</p>
              <p className="text-base font-semibold">{report.lagna.sign} ({report.lagna.degree_in_sign}°)</p>
            </div>
            <div>
              <p className="text-xs text-[var(--text-muted)]">Moon / Nakshatra</p>
              <p className="text-base font-semibold">{report.moon.sign}{report.moon.nakshatra ? ` · ${report.moon.nakshatra}` : ''}</p>
            </div>
            <div>
              <p className="text-xs text-[var(--text-muted)]">Active Dasha</p>
              <p className="text-base font-semibold">
                {report.timing.mahadasha?.lord ?? '—'} / {report.timing.antardasha?.lord ?? '—'}
              </p>
            </div>
            <div>
              <p className="text-xs text-[var(--text-muted)]">Badhaka</p>
              <p className="text-base font-semibold">{report.badhaka_sign} ({report.badhaka_lord})</p>
            </div>
          </Card>

          {(unstableVargas.length > 0 || report.bhava_chalit_cusp_warnings.length > 0 || report.pending_mercury_nature) && (
            <Callout tone="warning" title="Accuracy & Stability Notices">
              <ul className="list-disc space-y-1 pl-5 text-sm">
                {unstableVargas.length > 0 && (
                  <li>Within ±5 minutes of birth time, placements shift in: <strong>{unstableVargas.join(', ')}</strong>.</li>
                )}
                {report.bhava_chalit_cusp_warnings.map((cw) => (
                  <li key={`${cw.planet}-${cw.sign}`}>
                    <strong>{cw.planet}</strong> is at {cw.degree_in_sign}° {cw.sign} — {cw.note}
                  </li>
                ))}
                {report.pending_mercury_nature && (
                  <li><strong>Pending Mercury tie:</strong> equal benefic/malefic association; both classical readings are retained.</li>
                )}
              </ul>
            </Callout>
          )}

          <div className="flex flex-wrap gap-2">
            {DOMAIN_META.map((dom) => (
              <Button
                key={dom.id}
                size="sm"
                variant={activeDomain === dom.id ? 'primary' : 'secondary'}
                onClick={() => setActiveDomain(dom.id)}
              >
                {dom.label} ({report.domains?.[dom.id]?.length ?? 0})
              </Button>
            ))}
          </div>

          {confirmation && (
            <Card className="space-y-3">
              <div className="flex flex-wrap items-center justify-between gap-2">
                <h2 className="text-sm font-semibold">
                  3-Frame Confirmation ({confirmation.frames_checked.join(' · ')})
                </h2>
                <div className="flex flex-wrap gap-1.5">
                  {confirmation.status_tags.map((tag) => (
                    <StatusTagPill key={tag} tag={tag} />
                  ))}
                </div>
              </div>
              <p className="text-xs text-[var(--text-muted)]">
                Houses: {confirmation.houses.join(', ')} · Lords: {confirmation.house_lords.join(', ')}
              </p>
              <div className="grid gap-3 sm:grid-cols-2">
                <div>
                  <p className="text-xs font-semibold text-emerald-700 dark:text-emerald-300">Supporting</p>
                  <ul className="mt-1 list-disc space-y-1 pl-4 text-xs">
                    {confirmation.supporting.length > 0 ? confirmation.supporting.map((s) => <li key={s}>{s}</li>) : <li className="text-[var(--text-muted)]">None flagged</li>}
                  </ul>
                </div>
                <div>
                  <p className="text-xs font-semibold text-amber-800 dark:text-amber-300">Contradicting</p>
                  <ul className="mt-1 list-disc space-y-1 pl-4 text-xs">
                    {confirmation.contradicting.length > 0 ? confirmation.contradicting.map((c) => <li key={c}>{c}</li>) : <li className="text-[var(--text-muted)]">None flagged</li>}
                  </ul>
                </div>
              </div>
            </Card>
          )}

          <div className="space-y-4">
            {findings.length === 0 ? (
              <Card>
                <p className="text-sm text-[var(--text-muted)]">No specific rule hits triggered in this domain for the current chart.</p>
              </Card>
            ) : (
              findings.map((finding) => (
                <FindingCard key={finding.rule_id} finding={finding} modePreference={mode} />
              ))
            )}
          </div>

          {snapshots.length > 0 && (
            <Card className="space-y-2">
              <h2 className="text-sm font-semibold">Saved Local Snapshots ({snapshots.length})</h2>
              <ul className="space-y-1 text-xs text-[var(--text-muted)]">
                {snapshots.map((snap) => (
                  <li key={snap.id}>{new Date(snap.savedAt).toLocaleString()} — {snap.summary}</li>
                ))}
              </ul>
            </Card>
          )}
        </div>
      )}

      <div className="mt-8">
        <ForecastDisclaimer />
      </div>
      <p className="sr-only">{t('nav.chat')}</p>
    </Page>
  )
}
