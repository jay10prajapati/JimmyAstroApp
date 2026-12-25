// Chat markdown parser for assistant replies.
// SPDX-License-Identifier: AGPL-3.0-or-later

export type InlineNode =
  | { type: 'text'; value: string }
  | { type: 'strong'; children: InlineNode[] }
  | { type: 'em'; children: InlineNode[] }
  | { type: 'code'; value: string }
  | { type: 'link'; href: string; children: InlineNode[] }

export type BlockNode =
  | { type: 'heading'; level: 1 | 2 | 3 | 4 | 5 | 6; children: InlineNode[] }
  | { type: 'paragraph'; children: InlineNode[] }
  | { type: 'list'; ordered: boolean; items: InlineNode[][] }
  | { type: 'blockquote'; children: InlineNode[] }
  | { type: 'hr' }
  | { type: 'pre'; value: string }

const HEADING = /^(#{1,6})\s+(.+)$/
const UL_ITEM = /^\s*[-*+]\s+(.+)$/
const OL_ITEM = /^\s*\d+[.)]\s+(.+)$/
const HR = /^\s*(?:-{3,}|\*{3,}|_{3,})\s*$/
const FENCE = /^```/
const QUOTE = /^\s*>\s?(.*)$/

function isBlockStart(line: string): boolean {
  return HEADING.test(line) || UL_ITEM.test(line) || OL_ITEM.test(line) || HR.test(line) || FENCE.test(line) || QUOTE.test(line)
}

function safeHref(href: string): string | null {
  try {
    const url = new URL(href)
    return url.protocol === 'http:' || url.protocol === 'https:' ? url.href : null
  } catch {
    return null
  }
}

function pushText(nodes: InlineNode[], value: string) {
  if (!value) return
  const last = nodes[nodes.length - 1]
  if (last?.type === 'text') last.value += value
  else nodes.push({ type: 'text', value })
}

/** Parse inline markdown: `code`, **bold**, *italic*, and http(s) links. */
export function parseInline(text: string): InlineNode[] {
  const nodes: InlineNode[] = []
  let i = 0
  while (i < text.length) {
    if (text[i] === '`') {
      const end = text.indexOf('`', i + 1)
      if (end !== -1) {
        nodes.push({ type: 'code', value: text.slice(i + 1, end) })
        i = end + 1
        continue
      }
    }
    if (text.startsWith('**', i) || text.startsWith('__', i)) {
      const mark = text.slice(i, i + 2)
      const end = text.indexOf(mark, i + 2)
      if (end !== -1) {
        nodes.push({ type: 'strong', children: parseInline(text.slice(i + 2, end)) })
        i = end + 2
        continue
      }
    }
    if ((text[i] === '*' || text[i] === '_') && text[i + 1] !== text[i]) {
      const mark = text[i]
      const end = text.indexOf(mark, i + 1)
      if (end !== -1 && text[end + 1] !== mark) {
        nodes.push({ type: 'em', children: parseInline(text.slice(i + 1, end)) })
        i = end + 1
        continue
      }
    }
    if (text[i] === '[') {
      const close = text.indexOf(']', i + 1)
      if (close !== -1 && text[close + 1] === '(') {
        const hrefEnd = text.indexOf(')', close + 2)
        if (hrefEnd !== -1) {
          const href = safeHref(text.slice(close + 2, hrefEnd).trim())
          const label = text.slice(i + 1, close)
          if (href) nodes.push({ type: 'link', href, children: parseInline(label) })
          else pushText(nodes, text.slice(i, hrefEnd + 1))
          i = hrefEnd + 1
          continue
        }
      }
    }
    pushText(nodes, text[i])
    i += 1
  }
  return nodes
}

/** Parse a chat reply into headings, paragraphs, lists, and related blocks. */
export function parseMarkdown(source: string): BlockNode[] {
  const lines = source.replace(/\r\n/g, '\n').split('\n')
  const blocks: BlockNode[] = []
  let i = 0

  while (i < lines.length) {
    const line = lines[i]
    if (!line.trim()) {
      i += 1
      continue
    }

    if (FENCE.test(line)) {
      const body: string[] = []
      i += 1
      while (i < lines.length && !FENCE.test(lines[i])) {
        body.push(lines[i])
        i += 1
      }
      if (i < lines.length) i += 1
      blocks.push({ type: 'pre', value: body.join('\n') })
      continue
    }

    if (HR.test(line)) {
      blocks.push({ type: 'hr' })
      i += 1
      continue
    }

    const heading = line.match(HEADING)
    if (heading) {
      blocks.push({
        type: 'heading',
        level: heading[1].length as 1 | 2 | 3 | 4 | 5 | 6,
        children: parseInline(heading[2].trim()),
      })
      i += 1
      continue
    }

    if (QUOTE.test(line)) {
      const quoted: string[] = []
      while (i < lines.length && QUOTE.test(lines[i])) {
        quoted.push(lines[i].replace(QUOTE, '$1'))
        i += 1
      }
      blocks.push({ type: 'blockquote', children: parseInline(quoted.join(' ')) })
      continue
    }

    const unordered = UL_ITEM.test(line)
    const ordered = OL_ITEM.test(line)
    if (unordered || ordered) {
      const items: InlineNode[][] = []
      const itemRe = unordered ? UL_ITEM : OL_ITEM
      while (i < lines.length && itemRe.test(lines[i])) {
        const match = lines[i].match(itemRe)
        items.push(parseInline(match?.[1] ?? ''))
        i += 1
      }
      blocks.push({ type: 'list', ordered, items })
      continue
    }

    const para: string[] = [line]
    i += 1
    while (i < lines.length && lines[i].trim() && !isBlockStart(lines[i])) {
      para.push(lines[i])
      i += 1
    }
    blocks.push({ type: 'paragraph', children: parseInline(para.join(' ')) })
  }

  return blocks
}
