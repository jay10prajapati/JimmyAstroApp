// SPDX-License-Identifier: AGPL-3.0-or-later
import { describe, expect, it } from 'vitest'
import { parseInline, parseMarkdown } from './markdown'

describe('chat markdown', () => {
  it('parses headings, bold, and bullets from a model reply', () => {
    const blocks = parseMarkdown(`To understand how your mind works.

### 1. Emotional Style and Immediate Reactions (The Moon)
* **Placement:** Your Moon is in **Aries** in the **3rd house**.
* **Reflection:** Your emotional baseline is direct.

### 2. Intellectual Focus
* **Placement:** Your Mercury is in **Virgo**.
`)

    expect(blocks.map((block) => block.type)).toEqual(['paragraph', 'heading', 'list', 'heading', 'list'])
    expect(blocks[1]).toMatchObject({ type: 'heading', level: 3 })
    const firstList = blocks[2]
    expect(firstList.type).toBe('list')
    if (firstList.type === 'list') {
      expect(firstList.ordered).toBe(false)
      expect(firstList.items).toHaveLength(2)
      expect(firstList.items[0].some((node) => node.type === 'strong')).toBe(true)
    }
  })

  it('parses numbered lists and inline emphasis', () => {
    const blocks = parseMarkdown('1. First point\n2. Second **strong** point')
    expect(blocks).toHaveLength(1)
    expect(blocks[0]).toMatchObject({ type: 'list', ordered: true })
    expect(parseInline('plain **bold** and *italic*')).toEqual([
      { type: 'text', value: 'plain ' },
      { type: 'strong', children: [{ type: 'text', value: 'bold' }] },
      { type: 'text', value: ' and ' },
      { type: 'em', children: [{ type: 'text', value: 'italic' }] },
    ])
  })
})
