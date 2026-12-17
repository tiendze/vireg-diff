import { describe, expect, it } from 'vitest'
import { segments } from './highlight'

const joined = (text: string, spans: [number, number][]) =>
  segments(text, spans)
    .map((s) => s.text)
    .join('')

describe('segments', () => {
  it('marks a span in the middle', () => {
    expect(segments('a<b>c', [[1, 4]])).toEqual([
      { text: 'a', marked: false },
      { text: '<b>', marked: true },
      { text: 'c', marked: false },
    ])
  })

  it('merges overlapping spans into one marked segment', () => {
    const out = segments('abcdef', [
      [1, 3],
      [2, 4],
    ])
    expect(out.filter((s) => s.marked)).toEqual([{ text: 'bcd', marked: true }])
  })

  it('merges adjacent spans', () => {
    expect(
      segments('abcd', [
        [1, 2],
        [2, 3],
      ]),
    ).toEqual([
      { text: 'a', marked: false },
      { text: 'bc', marked: true },
      { text: 'd', marked: false },
    ])
  })

  it('accepts spans in any order', () => {
    expect(
      segments('abcdef', [
        [4, 5],
        [0, 1],
      ]),
    ).toEqual([
      { text: 'a', marked: true },
      { text: 'bcd', marked: false },
      { text: 'e', marked: true },
      { text: 'f', marked: false },
    ])
  })

  it('drops unlocatable, out-of-range and empty spans', () => {
    const plain = [{ text: 'abc', marked: false }]
    expect(segments('abc', [[-1, -1]])).toEqual(plain)
    expect(segments('abc', [[1, 4]])).toEqual(plain)
    expect(segments('abc', [[2, 2]])).toEqual(plain)
    expect(segments('abc', [[2, 1]])).toEqual(plain)
  })

  it('keeps a span ending exactly at the end of the text', () => {
    expect(segments('abc', [[1, 3]])).toEqual([
      { text: 'a', marked: false },
      { text: 'bc', marked: true },
    ])
  })

  it('returns one unmarked segment when there are no spans', () => {
    expect(segments('abc', [])).toEqual([{ text: 'abc', marked: false }])
  })

  it('returns [] for empty text', () => {
    expect(segments('', [])).toEqual([])
    expect(segments('', [[0, 1]])).toEqual([])
  })

  it('never emits empty segments and always rebuilds the original text', () => {
    const text = 'Điều 5. Thời hạn 30 ngày'
    const cases: [number, number][][] = [
      [],
      [[0, text.length]],
      [[0, 5]],
      [
        [3, 8],
        [6, 12],
        [12, 14],
        [-1, -1],
        [20, 99],
      ],
      [[text.length - 1, text.length]],
    ]
    for (const spans of cases) {
      expect(joined(text, spans)).toBe(text)
      expect(segments(text, spans).every((s) => s.text.length > 0)).toBe(true)
    }
  })
})
import { documentSegments, utf16Offsets } from './highlight'

it('keeps Python offsets through supplementary characters and separates evidence', () => {
  const text = '😀Điều 1\nKhoản 2'
  const offsets = utf16Offsets(text)
  expect(offsets[1]).toBe(2)
  const parts = documentSegments(text, offsets, [[1, 14]], [[9, 14]], [9, 14])
  expect(parts.map((part) => part.text).join('')).toBe(text)
  expect(parts.find((part) => part.target)?.text).toBe('hoản ')
  expect(parts.find((part) => part.target)?.kind).toBe('target')
})
