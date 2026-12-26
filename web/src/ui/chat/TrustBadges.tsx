// Reusable status badges and side-by-side supporting/contradicting evidence view.
// SPDX-License-Identifier: AGPL-3.0-or-later
import type { StoredFinding } from '@/state/chatStore'

const TAG_STYLE: Record<string, string> = {
  converging: 'bg-emerald-500/15 text-emerald-700 dark:text-emerald-300 border-emerald-500/30',
  mixed: 'bg-amber-500/15 text-amber-800 dark:text-amber-300 border-amber-500/30',
  conflicting: 'bg-rose-500/15 text-rose-700 dark:text-rose-300 border-rose-500/30',
  cancelled: 'bg-slate-500/15 text-slate-700 dark:text-slate-300 border-slate-500/30 line-through',
  pending_tie: 'bg-violet-500/15 text-violet-700 dark:text-violet-300 border-violet-500/30',
  time_sensitive: 'bg-orange-500/15 text-orange-800 dark:text-orange-300 border-orange-500/30',
}

const TAG_LABEL: Record<string, string> = {
  converging: 'Converging',
  mixed: 'Mixed',
  conflicting: 'Conflicting',
  cancelled: 'Cancelled',
  pending_tie: 'Pending Tie',
  time_sensitive: 'Time-Sensitive (±5m)',
}

export function StatusTagPill({ tag }: { tag: string }) {
  const cls = TAG_STYLE[tag] ?? 'bg-[var(--surface-2)] text-[var(--text-muted)] border-[var(--surface-border)]'
  return (
    <span className={`inline-flex items-center rounded-full border px-2.5 py-0.5 text-xs font-medium ${cls}`}>
      {TAG_LABEL[tag] ?? tag}
    </span>
  )
}

export function FindingCard({
  finding,
  modePreference,
}: {
  finding: StoredFinding
  modePreference: 'traditional' | 'coaching'
}) {
  const body = modePreference === 'traditional' ? finding.traditional_text : finding.coaching_text
  return (
    <div className="rounded-2xl border border-[var(--surface-border)] bg-[var(--surface-2)] p-4 space-y-3">
      <div className="flex flex-wrap items-start justify-between gap-2">
        <h3 className="text-base font-semibold leading-snug">{finding.title}</h3>
        <div className="flex flex-wrap gap-1.5">
          {finding.status_tags.map((tag) => (
            <StatusTagPill key={tag} tag={tag} />
          ))}
        </div>
      </div>
      <p className="text-sm leading-relaxed text-[var(--text)]">{body}</p>
      {(finding.supporting_factors.length > 0 || finding.contradicting_factors.length > 0) && (
        <div className="grid gap-3 pt-1 sm:grid-cols-2">
          <div className="rounded-xl border border-emerald-500/20 bg-emerald-500/5 p-3">
            <p className="text-xs font-semibold uppercase tracking-wide text-emerald-700 dark:text-emerald-300">
              Supporting Factors
            </p>
            {finding.supporting_factors.length === 0 ? (
              <p className="mt-1 text-xs text-[var(--text-muted)]">None flagged</p>
            ) : (
              <ul className="mt-1 list-disc space-y-1 pl-4 text-xs text-[var(--text)]">
                {finding.supporting_factors.map((item) => (
                  <li key={item}>{item}</li>
                ))}
              </ul>
            )}
          </div>
          <div className="rounded-xl border border-amber-500/25 bg-amber-500/5 p-3">
            <p className="text-xs font-semibold uppercase tracking-wide text-amber-800 dark:text-amber-300">
              Contradicting / Qualifiers
            </p>
            {finding.contradicting_factors.length === 0 ? (
              <p className="mt-1 text-xs text-[var(--text-muted)]">None flagged</p>
            ) : (
              <ul className="mt-1 list-disc space-y-1 pl-4 text-xs text-[var(--text)]">
                {finding.contradicting_factors.map((item) => (
                  <li key={item}>{item}</li>
                ))}
              </ul>
            )}
          </div>
        </div>
      )}
      <p className="text-xs text-[var(--text-muted)]">
        <span className="font-medium">Source:</span> {finding.source}
      </p>
    </div>
  )
}
