import { describe, expect, it } from 'vitest'
import { compareText } from './textDiff'
import { documentSegments, matchesSource, utf16Offsets } from './highlight'

describe('text diff', () => {
  it('uses source code-point spans and matches words across a split without marking the intervening text', () => {
    const old = '😀 Giữ hai năm.'
    const next = '😀 Giữ\nNgoài nhóm\nba năm.'
    expect(compareText(old, next, [[0, 14]], [[0, 5], [17, 24]])).toEqual({
      old: [[6, 9]], new: [[17, 19]], coarse: false,
    })
  })

  it('handles a missing side without taking in text outside the selected nodes', () => {
    expect(compareText('Giữ\n😀 mới', '', [[4, 9]], [])).toEqual({ old: [[4, 9]], new: [], coarse: false })
  })

  it('marks a merged group on its own source without rewriting Unicode', () => {
    const old = '😀 Giữ\nriêng\nhai năm.'
    const next = '😀 Giữ ba năm.'
    const diff = compareText(old, next, [[0, 5], [12, 20]], [[0, 13]])
    const offsets = utf16Offsets(next)
    const parts = documentSegments(next, offsets, [[0, 13]], [], undefined, true, { spans: diff.new, kind: 'added' })
    expect(parts.map((part) => part.text).join('')).toBe(next)
    expect(parts.filter((part) => part.kind === 'added').map((part) => part.text)).toEqual(['ba'])
    expect(matchesSource(next, offsets, [6, 8], 'ba')).toBe(true)
    expect(matchesSource(next, offsets, [6, 8], 'bá')).toBe(false)
    expect(matchesSource(next, offsets, [-1, -1], 'ba')).toBe(false)
  })
})
