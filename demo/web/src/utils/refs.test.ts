import { describe, expect, it } from 'vitest'
import type { ChangeView, NodeView } from '../types'
import { clauseLabel, findNode, nodeLabel, nodeTargetSpans, refLabel, refSide, resolveRef, rowLabel, type Trees } from './refs'

function node(id: string, level: NodeView['level'], number: string, span: [number, number]): NodeView {
  return { id, level, number, title: '', span }
}

function change(old_ids: string[], new_ids: string[]): ChangeView {
  return {
    pair_id: `${old_ids.join('+')}|${new_ids.join('+')}`,
    old_ids,
    new_ids,
    labels: ['REWORDED'],
    indirect: false,
    via_refs: [],
    explanation: '',
    citations: [],
    verify_notes: [],
    error: null,
    method: 'c2',
    spans: { old: [], new: [] },
  }
}

const trees: Trees = {
  old: {
    text: '',
    nodes: [
      node('p1@old/c2', 'chuong', 'II', [0, 100]),
      node('p1@old/d6', 'dieu', '6', [0, 100]),
      node('p1@old/d6/k3', 'khoan', '3', [40, 80]),
      node('p1@old/d6/k3/pa', 'diem', 'a', [50, 60]),
      node('p1@old/d16', 'dieu', '16', [100, 150]),
      node('p1@old/d1', 'dieu', '1', [150, 160]),
      node('p1@old/d10', 'dieu', '10', [160, 170]),
    ],
  },
  new: { text: '', nodes: [node('p1@new/d6', 'dieu', '6', [0, 90])] },
}

describe('refSide and findNode', () => {
  it('reads the side from the id', () => {
    expect(refSide('p1@old/d6/k3')).toBe('old')
    expect(refSide('p1@new/d6')).toBe('new')
    expect(refSide('d6')).toBeNull()
  })

  it('finds a node on its own side only', () => {
    expect(findNode(trees, 'p1@old/d6/k3')?.number).toBe('3')
    expect(findNode(trees, 'p1@new/d6/k3')).toBeNull()
    expect(findNode(trees, 'd6')).toBeNull()
  })
})

describe('labels', () => {
  it('names a khoản with its Điều, a điểm with both, and a Điều alone', () => {
    expect(nodeLabel(trees, 'p1@old/d6/k3')).toBe('Khoản 3 Điều 6')
    expect(nodeLabel(trees, 'p1@old/d6/k3/pa')).toBe('Điểm a Khoản 3 Điều 6')
    expect(nodeLabel(trees, 'p1@old/d16')).toBe('Điều 16')
    expect(nodeLabel(trees, 'p1@old/c2')).toBe('Chương II')
  })

  it('adds the side, and falls back to the short id for a missing node', () => {
    expect(refLabel(trees, 'p1@old/d6/k3')).toBe('Khoản 3 Điều 6 · bản cũ')
    expect(refLabel(trees, 'p1@new/d6')).toBe('Điều 6 · bản mới')
    expect(nodeLabel(trees, 'p1@old/d99/k1')).toBeNull()
    expect(refLabel(trees, 'p1@old/d99/k1')).toBe('d99/k1 · bản cũ')
    expect(refLabel(trees, 'weird')).toBe('weird')
  })
})

describe('rowLabel', () => {
  const ids = (old_ids: string[], new_ids: string[], labels: ChangeView['labels'] = ['REWORDED']) => ({ old_ids, new_ids, labels })

  it('names both sides, with the short ids as the title', () => {
    expect(rowLabel(trees, ids(['p1@old/d6/k3'], ['p1@new/d6']))).toEqual({ text: 'Khoản 3 Điều 6 → Điều 6', title: 'd6/k3 → d6' })
  })

  it('shows a label once when both sides read the same', () => {
    expect(rowLabel(trees, ids(['p1@old/d6'], ['p1@new/d6'])).text).toBe('Điều 6')
  })

  it('keeps both sides for MOVED, even when they read the same', () => {
    expect(rowLabel(trees, ids(['p1@old/d6'], ['p1@new/d6'], ['MOVED'])).text).toBe('Điều 6 → Điều 6')
    expect(rowLabel(trees, ids(['p1@old/d6'], ['p1@new/d6'], ['REWORDED', 'MOVED'])).text).toBe('Điều 6 → Điều 6')
  })

  it('marks an empty side', () => {
    expect(rowLabel(trees, ids([], ['p1@new/d6']))).toEqual({ text: '— (không có ở bản cũ) → Điều 6', title: '— → d6' })
    expect(rowLabel(trees, ids(['p1@old/d16'], [])).text).toBe('Điều 16 → — (không có ở bản mới)')
  })

  it('joins several ids and falls back to the short id for a missing node', () => {
    expect(rowLabel(trees, ids(['p1@old/d6/k3', 'p1@old/d99'], ['p1@new/d7'])).text).toBe('Khoản 3 Điều 6, d99 → d7')
    expect(clauseLabel(trees, 'p1@old/d99/k1')).toBe('d99/k1')
    expect(clauseLabel(undefined, 'p1@old/d6')).toBe('d6')
    expect(rowLabel(undefined, ids(['p1@old/d6'], ['p1@new/d6'])).text).toBe('d6')
  })
})

describe('resolveRef', () => {
  const changes = [
    change(['p1@old/d1'], ['p1@new/d1']),
    change(['p1@old/d6/k3/pa'], ['p1@new/d6/k2/pa']),
    change(['p1@old/d6/k1'], []),
    change(['p1@old/d16'], ['p1@new/d17']),
    change([], ['p1@new/d6/k3']),
  ]

  it('selects the change that has exactly that id', () => {
    expect(resolveRef(trees, changes, 'p1@old/d16')).toEqual({ kind: 'change', index: 3 })
    expect(resolveRef(trees, changes, 'p1@new/d17')).toEqual({ kind: 'change', index: 3 })
    expect(resolveRef(trees, changes, 'p1@old/d1')).toEqual({ kind: 'change', index: 0 })
  })

  it('falls back to the node and the changes inside it, on the same side', () => {
    expect(resolveRef(trees, changes, 'p1@old/d6')).toEqual({
      kind: 'node',
      id: 'p1@old/d6',
      side: 'old',
      node: trees.old.nodes[1],
      related: [1, 2],
    })
  })

  it('does not treat d10 as inside d1', () => {
    const target = resolveRef(trees, [change(['p1@old/d10/k1'], [])], 'p1@old/d1')
    expect(target).toMatchObject({ kind: 'node', related: [] })
  })

  it('returns a node target with no node for a missing id', () => {
    expect(resolveRef(trees, changes, 'p1@old/d99/k1')).toEqual({
      kind: 'node',
      id: 'p1@old/d99/k1',
      side: 'old',
      node: null,
      related: [],
    })
  })
})

describe('nodeTargetSpans', () => {
  it('marks the node on its side and the related changes on the other', () => {
    const changes = [
      { ...change(['p1@old/d6/k1'], ['p1@new/d6/k1']), spans: { old: [[1, 2]], new: [[10, 20]] } } as ChangeView,
      { ...change(['p1@old/d6/k2'], ['p1@new/d7']), spans: { old: [[3, 4]], new: [[30, 40]] } } as ChangeView,
    ]
    const target = resolveRef(trees, changes, 'p1@old/d6')
    if (target.kind !== 'node') throw new Error('expected a node target')
    expect(nodeTargetSpans(changes, target)).toEqual({ old: [[0, 100]], new: [[10, 20], [30, 40]] })
  })

  it('marks nothing on the node side when the node is missing', () => {
    const target = resolveRef(trees, [], 'p1@new/d9')
    if (target.kind !== 'node') throw new Error('expected a node target')
    expect(nodeTargetSpans([], target)).toEqual({ old: [], new: [] })
  })
})
