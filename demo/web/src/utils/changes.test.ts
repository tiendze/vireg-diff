import { describe, expect, it } from 'vitest'
import type { ChangeView, Label } from '../types'
import { NO_LABEL, filterChanges, isHiddenByDefault, labelCounts, primaryLabel, shortId } from './changes'

function change(labels: Label[], extra: Partial<ChangeView> = {}): ChangeView {
  return {
    pair_id: 'p1@old/d1|p1@new/d1',
    old_ids: ['p1@old/d1'],
    new_ids: ['p1@new/d1'],
    labels,
    indirect: false,
    via_refs: [],
    explanation: '',
    citations: [],
    verify_notes: [],
    error: null,
    method: 'c2',
    spans: { old: [], new: [] },
    ...extra,
  }
}

const unchanged = change(['UNCHANGED'])
const indirect = change(['UNCHANGED'], { indirect: true, via_refs: ['p1@old/d16'] })
const unchangedError = change(['UNCHANGED'], { error: 'schema error' })
const number = change(['MODIFIED_NUMBER', 'MODIFIED_SCOPE'])
const added = change(['ADDED'])
const noLabel = change([], { error: 'empty labels' })

describe('primaryLabel', () => {
  it('is the first label, or NO_LABEL when labels is empty', () => {
    expect(primaryLabel(number)).toBe('MODIFIED_NUMBER')
    expect(primaryLabel(noLabel)).toBe(NO_LABEL)
    expect(primaryLabel(change([]))).toBe(NO_LABEL)
  })
})

describe('isHiddenByDefault', () => {
  it('hides a plain UNCHANGED change', () => {
    expect(isHiddenByDefault(unchanged)).toBe(true)
  })

  it('keeps indirect and error changes visible', () => {
    expect(isHiddenByDefault(indirect)).toBe(false)
    expect(isHiddenByDefault(unchangedError)).toBe(false)
  })

  it('keeps other labels and empty labels visible', () => {
    expect(isHiddenByDefault(number)).toBe(false)
    expect(isHiddenByDefault(change(['ADDED', 'UNCHANGED']))).toBe(false)
    expect(isHiddenByDefault(change([]))).toBe(false)
  })
})

describe('labelCounts', () => {
  it('counts each change once, by its primary label', () => {
    const counts = labelCounts([unchanged, indirect, number, added, added, noLabel])
    expect(counts.get('UNCHANGED')).toBe(2)
    expect(counts.get('MODIFIED_NUMBER')).toBe(1)
    expect(counts.get('MODIFIED_SCOPE')).toBeUndefined()
    expect(counts.get('ADDED')).toBe(2)
    expect(counts.get(NO_LABEL)).toBe(1)
  })

  it('is empty for no changes', () => {
    expect(labelCounts([]).size).toBe(0)
  })
})

describe('filterChanges', () => {
  const all = [unchanged, indirect, unchangedError, number, added, noLabel]

  it('keeps everything with no filter and the toggle off', () => {
    expect(filterChanges(all, new Set(), false)).toEqual(all.map((c, index) => ({ change: c, index })))
  })

  it('hides only plain UNCHANGED changes when the toggle is on', () => {
    const kept = filterChanges(all, new Set(), true).map((v) => v.index)
    expect(kept).toEqual([1, 2, 3, 4, 5])
  })

  it('keeps the original index of each change', () => {
    expect(filterChanges([unchanged, added], new Set(['ADDED']), true)).toEqual([{ change: added, index: 1 }])
  })

  it('filters by primary label only (error and no-label changes stay)', () => {
    const kept = filterChanges(all, new Set(['MODIFIED_SCOPE']), false).map((v) => v.index)
    expect(kept).toEqual([2, 5])
  })

  it('never filters out a change with an error or with no label', () => {
    const blankNoError = change([])
    const kept = filterChanges([...all, blankNoError], new Set(['MODIFIED_OBLIGATION']), true)
    expect(kept.map((v) => v.change)).toEqual([unchangedError, noLabel, blankNoError])
  })

  it('accepts several labels and the no-label bucket', () => {
    const kept = filterChanges(all, new Set(['MODIFIED_NUMBER', NO_LABEL]), true).map((v) => v.index)
    expect(kept).toEqual([2, 3, 5])
  })

  it('shows every UNCHANGED change when UNCHANGED is picked, even with the toggle on', () => {
    const kept = filterChanges(all, new Set(['UNCHANGED']), true).map((v) => v.index)
    expect(kept).toEqual([0, 1, 2, 5])
  })
})

describe('shortId', () => {
  it('strips the doc pair and side prefix', () => {
    expect(shortId('p1@old/d3/k1')).toBe('d3/k1')
    expect(shortId('synth-p1-xref-0@new/d3/k1')).toBe('d3/k1')
  })

  it('can keep the side as a prefix', () => {
    expect(shortId('p2@old/d16', true)).toBe('old:d16')
    expect(shortId('synth-p5-basic@new/c1/d2/k3/a', true)).toBe('new:c1/d2/k3/a')
  })

  it('returns an id it does not recognise unchanged', () => {
    expect(shortId('d3/k1')).toBe('d3/k1')
    expect(shortId('p1@mid/d3', true)).toBe('p1@mid/d3')
  })
})
