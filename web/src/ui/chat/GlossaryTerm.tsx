// Accessible plain-English tooltip chip for transliterated Sanskrit Jyotish terms.
// SPDX-License-Identifier: AGPL-3.0-or-later
import type { StoredGlossaryTerm } from '@/state/chatStore'

export function GlossaryList({ terms }: { terms: StoredGlossaryTerm[] }) {
  if (!terms.length) return null
  return (
    <details className="rounded-xl border border-[var(--surface-border)] px-4 py-3">
      <summary className="cursor-pointer text-sm font-medium">Sanskrit Glossary ({terms.length})</summary>
      <dl className="mt-3 grid gap-2 sm:grid-cols-2">
        {terms.map((item) => (
          <div key={item.term} className="rounded-lg bg-[var(--surface-2)] px-3 py-2">
            <dt className="text-xs font-semibold text-[var(--text)]">{item.term}</dt>
            <dd className="mt-0.5 text-xs leading-relaxed text-[var(--text-muted)]">{item.definition}</dd>
          </div>
        ))}
      </dl>
    </details>
  )
}
