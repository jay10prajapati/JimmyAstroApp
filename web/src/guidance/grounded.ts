// Direct question-specific Markdown writer for server-free non-AI replies.
// SPDX-License-Identifier: AGPL-3.0-or-later
import type { StoredFinding, StoredGlossaryTerm } from '@/state/chatStore'
import knowledge from './generated/knowledge.json'
import type { EvidencePacket, HouseDetailPacket, PlanetDetailPacket } from './queryRouter'

function formatPlanet(pd: PlanetDetailPacket): string {
  const pl = pd.placement
  const flags: string[] = []
  if (pl.retrograde) flags.push('retrograde')
  if (pd.combust) flags.push('combust')
  if (pd.yogakaraka) flags.push('Yogakaraka')
  if (pd.dasha_active) flags.push('ACTIVE dasha lord')
  const flagStr = flags.length ? ` (${flags.join(', ')})` : ''
  const lines = [
    `### ${pd.planet}${flagStr} — ${pl.sign} ${pl.degree_in_sign}° · House ${pl.house_from_lagna} from Lagna (House ${pl.house_from_moon} from Moon)`,
    `- **Nakshatra:** ${pl.nakshatra ?? '—'} (pada ${pl.pada ?? '—'}) · **Dignity:** ${pd.dignity} · **Shadbala ratio:** ${pd.shadbala_ratio ?? 'n/a'}`,
    `- **Functional role:** ${pd.role} · **Houses owned:** ${pd.houses_owned.join(', ') || 'none (node)'} · **SAV in sign:** ${pd.sav_in_sign}`,
  ]
  if (pd.conjunctions.length) lines.push(`- **Conjunctions:** ${pd.conjunctions.map((c) => `${c.with} (${c.orb_deg}°)`).join(', ')}`)
  if (pd.aspects_given.length) lines.push(`- **Aspects cast on:** ${pd.aspects_given.join(', ')}`)
  if (pd.aspects_received.length) lines.push(`- **Aspected by:** ${pd.aspects_received.join(', ')}`)
  if (pd.dispositor_chain.length) lines.push(`- **Dispositor chain:** ${pd.dispositor_chain.join(' → ')}`)
  if (pd.classical_planet_in_house) lines.push(`- **Classical reading:** ${pd.classical_planet_in_house}`)
  for (const ln of pd.classical_lord_in_house.slice(0, 2)) lines.push(`- **Lordship reading:** ${ln}`)
  return lines.join('\n')
}

function formatHouse(hd: HouseDetailPacket): string {
  const occ = hd.occupants.length ? hd.occupants.join(', ') : 'empty'
  const lines = [
    `- **House ${hd.house} (${hd.sign}):** lord **${hd.lord}** placed in House ${hd.lord_placed_in_house} · occupants: ${occ} · SAV bindus: ${hd.sav_points}`,
  ]
  if (hd.classical_lord_note) lines.push(`  - ${hd.classical_lord_note}`)
  return lines.join('\n')
}

function formatFinding(f: StoredFinding, mode: 'traditional' | 'coaching'): string {
  const text = mode === 'traditional' ? f.traditional_text : f.coaching_text
  const lines = [`### ${f.title}  \`[${f.status_tags.join(', ')}]\``, text]
  if (f.supporting_factors.length) lines.push(`- **Supporting:** ${f.supporting_factors.join('; ')}`)
  if (f.contradicting_factors.length) lines.push(`- **Contradicting / qualifiers:** ${f.contradicting_factors.join('; ')}`)
  lines.push(`- *Source:* ${f.source}`)
  return lines.join('\n')
}

export function writeGroundedAnswer(packet: EvidencePacket, mode: 'traditional' | 'coaching'): string {
  const md = packet.timing.mahadasha?.lord ?? 'unknown'
  const ad = packet.timing.antardasha?.lord
  const periodLine = ad ? `${md} mahadasha, ${ad} antardasha` : `${md} mahadasha`
  const sections: string[] = [
    `**Focus detected:** \`${packet.intents.join(', ')}\` · **Lagna:** ${packet.lagna.sign} · **Active dasha:** ${periodLine}`,
  ]
  if (packet.focused_houses.length) {
    sections.push(`## Relevant Houses\n${packet.focused_houses.map(formatHouse).join('\n')}`)
  }
  if (packet.focused_planets.length) {
    const count = packet.intents.includes('planet_focus') ? 3 : 2
    sections.push(packet.focused_planets.slice(0, count).map(formatPlanet).join('\n\n'))
  }
  if (packet.findings.length) {
    sections.push(`## Matched Classical Rules\n\n${packet.findings.slice(0, 4).map((f) => formatFinding(f, mode)).join('\n\n')}`)
  }
  if (packet.rag_hits.length) {
    sections.push(
      `## Classical Reference Excerpts\n${packet.rag_hits.map((h) => `- **${h.heading}** *(${h.source})*: ${h.excerpt}`).join('\n')}`,
    )
  }
  if (packet.sensitivity_warnings.length) {
    sections.push(`**Birth-time & cusp notes:**\n${packet.sensitivity_warnings.map((w) => `- ${w}`).join('\n')}`)
  }
  sections.push(`*You asked:* ${packet.question.trim()}`)
  sections.push('Traditional Parashari indications are for self-reflection and learning — not guaranteed predictions or medical, legal, financial, or psychiatric advice.')
  return sections.join('\n\n')
}

export function collectGlossaryTerms(text: string): StoredGlossaryTerm[] {
  const lower = text.toLowerCase()
  const out: StoredGlossaryTerm[] = []
  for (const [term, definition] of Object.entries(knowledge.glossary as Record<string, string>)) {
    if (lower.includes(term.toLowerCase())) out.push({ term, definition })
    if (out.length >= 12) break
  }
  return out
}
