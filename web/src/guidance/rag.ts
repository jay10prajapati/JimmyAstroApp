// Heading-aware pure-TypeScript BM25 retriever over bundled classical Parashari .md packs.
// Mirrors backend/rag.py with zero external dependencies.
// SPDX-License-Identifier: AGPL-3.0-or-later
import knowledge from './generated/knowledge.json'

export interface RagHit {
  source: string
  heading: string
  score: number
  excerpt: string
}

interface Chunk {
  source: string
  heading: string
  text: string
  tf: Map<string, number>
  length: number
}

const STOP_WORDS = new Set([
  'what', 'when', 'where', 'which', 'with', 'that', 'this', 'about', 'from',
  'have', 'will', 'your', 'chart', 'does', 'into', 'their', 'them', 'they',
  'then', 'than', 'more', 'some', 'such', 'also', 'been', 'being', 'were',
  'would', 'could', 'should', 'there', 'here', 'tell', 'give', 'show', 'read',
  'house', 'houses', 'planet', 'planets', 'sign', 'signs',
])

const K1 = 1.5
const B = 0.75

function stem(word: string): string {
  const w = word.toLowerCase()
  for (const suffix of ['ings', 'ing', 'tion', 'ions', 'ment', 'ness', 'ied', 'ies', 'ed', 'es', 's']) {
    if (w.length > suffix.length + 3 && w.endsWith(suffix)) {
      if (suffix === 'ies' || suffix === 'ied') return `${w.slice(0, -3)}y`
      return w.slice(0, -suffix.length)
    }
  }
  return w
}

function tokenize(text: string, filterStops = true): string[] {
  const matches = text.toLowerCase().match(/[a-z0-9]{2,}/g) ?? []
  const out: string[] = []
  for (const raw of matches) {
    if (filterStops && STOP_WORDS.has(raw)) continue
    out.push(stem(raw))
  }
  return out
}

function buildChunks(): Chunk[] {
  const chunks: Chunk[] = []
  for (const doc of knowledge.docs) {
    const stack: { level: number; title: string }[] = []
    let buf: string[] = []
    const flush = () => {
      const body = buf.join('\n').trim()
      buf = []
      if (body.length < 30) return
      const heading = stack.map((x) => x.title).join(' > ') || doc.source.replace(/\.md$/i, '')
      const hTokens = tokenize(heading, false)
      const bTokens = tokenize(body, true)
      const combined = [...hTokens, ...hTokens, ...bTokens]
      if (!combined.length) return
      const tf = new Map<string, number>()
      for (const tok of combined) tf.set(tok, (tf.get(tok) ?? 0) + 1)
      chunks.push({ source: doc.source, heading, text: body.slice(0, 700), tf, length: combined.length })
    }
    for (const line of doc.content.split(/\r?\n/)) {
      const m = /^(#{1,4})\s+(.+?)\s*$/.exec(line.trim())
      if (m) {
        flush()
        const level = m[1]!.length
        const title = m[2]!.trim()
        while (stack.length && stack[stack.length - 1]!.level >= level) stack.pop()
        stack.push({ level, title })
        continue
      }
      if (!line.trim()) {
        if (buf.reduce((s, x) => s + x.length, 0) >= 180) flush()
        else buf.push('')
        continue
      }
      buf.push(line)
    }
    flush()
  }
  return chunks
}

let CACHED_CHUNKS: Chunk[] | null = null

export function searchClassicalTexts(query: string, maxHits = 4): RagHit[] {
  let qTokens = tokenize(query, true)
  if (!qTokens.length) qTokens = tokenize(query, false)
  if (!qTokens.length) return []

  const chunks = (CACHED_CHUNKS ??= buildChunks())
  if (!chunks.length) return []

  const nDocs = chunks.length
  const avgDl = chunks.reduce((s, ch) => s + ch.length, 0) / nDocs
  const uniqueQ = Array.from(new Set(qTokens))
  const df = new Map<string, number>()
  for (const tok of uniqueQ) {
    df.set(tok, chunks.reduce((s, ch) => s + (ch.tf.has(tok) ? 1 : 0), 0))
  }

  const scored: { score: number; ch: Chunk }[] = []
  for (const ch of chunks) {
    let score = 0
    for (const tok of uniqueQ) {
      const tf = ch.tf.get(tok) ?? 0
      if (!tf) continue
      const d = df.get(tok) ?? 0
      const idf = Math.log(1 + (nDocs - d + 0.5) / (d + 0.5))
      const denom = tf + K1 * (1 - B + B * (ch.length / avgDl))
      score += (idf * tf * (K1 + 1)) / denom
    }
    if (score > 0) scored.push({ score, ch })
  }

  scored.sort((a, b) => b.score - a.score)
  return scored.slice(0, maxHits).map(({ score, ch }) => ({
    source: ch.source,
    heading: ch.heading,
    score: Math.round(score * 1000) / 1000,
    excerpt: ch.text,
  }))
}
