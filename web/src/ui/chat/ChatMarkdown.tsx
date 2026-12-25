// Render assistant chat replies as headings, lists, and emphasis.
// SPDX-License-Identifier: AGPL-3.0-or-later
import type { ReactNode } from 'react'
import { parseMarkdown, type BlockNode, type InlineNode } from './markdown'

function Inline({ nodes }: { nodes: InlineNode[] }) {
  return nodes.map((node, index) => {
    if (node.type === 'text') return <span key={index}>{node.value}</span>
    if (node.type === 'code') {
      return (
        <code key={index} className="rounded-md bg-[var(--bg)] px-1.5 py-0.5 font-mono text-[0.85em]">
          {node.value}
        </code>
      )
    }
    if (node.type === 'strong') {
      return (
        <strong key={index} className="font-semibold text-[var(--text)]">
          <Inline nodes={node.children} />
        </strong>
      )
    }
    if (node.type === 'em') {
      return (
        <em key={index}>
          <Inline nodes={node.children} />
        </em>
      )
    }
    return (
      <a key={index} href={node.href} target="_blank" rel="noreferrer" className="text-[var(--accent-text)] underline underline-offset-2">
        <Inline nodes={node.children} />
      </a>
    )
  })
}

const HEADING_CLASS: Record<number, string> = {
  1: 'font-display text-xl font-semibold tracking-tight',
  2: 'font-display text-lg font-semibold tracking-tight',
  3: 'font-display text-[1.05rem] font-semibold tracking-tight',
  4: 'text-[0.98rem] font-semibold',
  5: 'text-[0.95rem] font-semibold',
  6: 'text-[0.95rem] font-semibold',
}

function Block({ block }: { block: BlockNode }) {
  if (block.type === 'heading') {
    const Tag = `h${block.level}` as const
    return (
      <Tag className={`${HEADING_CLASS[block.level]} mt-4 text-[var(--text)] first:mt-0`}>
        <Inline nodes={block.children} />
      </Tag>
    )
  }
  if (block.type === 'paragraph') {
    return (
      <p className="text-[0.95rem] leading-relaxed">
        <Inline nodes={block.children} />
      </p>
    )
  }
  if (block.type === 'list') {
    const List = block.ordered ? 'ol' : 'ul'
    return (
      <List className={`${block.ordered ? 'list-decimal' : 'list-disc'} space-y-1.5 pl-5 text-[0.95rem] leading-relaxed`}>
        {block.items.map((item, index) => (
          <li key={index}>
            <Inline nodes={item} />
          </li>
        ))}
      </List>
    )
  }
  if (block.type === 'blockquote') {
    return (
      <blockquote className="border-l-2 border-[var(--accent)] pl-3 text-[0.95rem] leading-relaxed text-[var(--text-muted)]">
        <Inline nodes={block.children} />
      </blockquote>
    )
  }
  if (block.type === 'hr') return <hr className="border-[var(--surface-border)]" />
  return (
    <pre className="overflow-x-auto rounded-xl bg-[var(--bg)] px-3 py-2 font-mono text-[0.85rem] leading-relaxed">
      {block.value}
    </pre>
  )
}

export function ChatMarkdown({ text }: { text: string }): ReactNode {
  const blocks = parseMarkdown(text)
  if (blocks.length === 0) return <p className="whitespace-pre-wrap text-[0.95rem] leading-relaxed">{text}</p>
  return (
    <div className="chat-markdown space-y-3">
      {blocks.map((block, index) => (
        <Block key={index} block={block} />
      ))}
    </div>
  )
}
