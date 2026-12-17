import { SIDE_NAME } from '../styles'
import type { ChangeView, Level, NodeView, Side, TreeView } from '../types'
import { shortId } from './changes'

export type Trees = { old: TreeView; new: TreeView }

/** Where clicking a referenced id leads. */
export type RefTarget =
  | { kind: 'change'; index: number }
  | {
      kind: 'node'
      id: string
      /** null when the id names no side */
      side: Side | null
      /** null when the bundle has no such node */
      node: NodeView | null
      /** indices of the changes on the node itself or on its descendants */
      related: number[]
    }

const LEVEL_NAME: Record<Level, string> = { chuong: 'Chương', dieu: 'Điều', khoan: 'Khoản', diem: 'Điểm' }
const indexes = new WeakMap<TreeView, ReadonlyMap<string, NodeView>>()

/** Bundle trees are immutable for the lifetime of a loaded run. */
export function nodeIndex(tree: TreeView): ReadonlyMap<string, NodeView> {
  let index = indexes.get(tree)
  if (!index) {
    index = new Map(tree.nodes.map((node) => [node.id, node]))
    indexes.set(tree, index)
  }
  return index
}

/** "p1@old/d3/k1" -> "old". */
export function refSide(id: string): Side | null {
  if (id.includes('@old/')) return 'old'
  if (id.includes('@new/')) return 'new'
  return null
}

export function findNode(trees: Trees, id: string): NodeView | null {
  const side = refSide(id)
  return side === null ? null : nodeIndex(trees[side]).get(id) ?? null
}

/** "Khoản 3 Điều 6" for "p1@old/d6/k3": the node and its ancestors in the id path, innermost first. Null when the node is missing. */
export function nodeLabel(trees: Trees, id: string): string | null {
  if (findNode(trees, id) === null) return null
  const at = id.indexOf('/', id.indexOf('@'))
  const parts: string[] = []
  for (let end = id.length; end > at; end = id.lastIndexOf('/', end - 1)) {
    const node = findNode(trees, id.slice(0, end))
    if (node) parts.push(node.number ? `${LEVEL_NAME[node.level]} ${node.number}` : LEVEL_NAME[node.level])
  }
  return parts.join(' ')
}

/** "Khoản 3 Điều 6 · bản cũ"; the short id instead when the node is missing. */
export function refLabel(trees: Trees, id: string): string {
  const side = refSide(id)
  const name = nodeLabel(trees, id) ?? shortId(id)
  return side === null ? name : `${name} · ${SIDE_NAME[side].toLowerCase()}`
}

/** "Khoản 1 Điều 2", or the short id when the node is missing (or there are no trees). */
export function clauseLabel(trees: Trees | undefined, id: string): string {
  return (trees && nodeLabel(trees, id)) || shortId(id)
}

/** clauseLabel with the side: refLabel, or "old:d2/k1" without trees. For places that do not show the side otherwise. */
export function sidedLabel(trees: Trees | undefined, id: string): string {
  return trees ? refLabel(trees, id) : shortId(id, true)
}

/** Clause names joined with ", "; null for none. */
export function clauseList(trees: Trees | undefined, ids: string[]): string | null {
  return ids.length > 0 ? ids.map((id) => clauseLabel(trees, id)).join(', ') : null
}

/** Short ids joined with ", ", "—" for none: the technical tooltip. */
export function shortIds(ids: string[]): string {
  return ids.length > 0 ? ids.map((id) => shortId(id)).join(', ') : '—'
}

/**
 * A change's clauses for a list row: "Khoản 1 Điều 2 → Khoản 1 Điều 3", once when both sides read the same
 * (except MOVED, where the move is the point), "— (không có ở bản cũ)" for an empty side.
 * title holds the short ids.
 */
export function rowLabel(trees: Trees | undefined, change: Pick<ChangeView, 'old_ids' | 'new_ids' | 'labels'>): { text: string; title: string } {
  const old = clauseList(trees, change.old_ids)
  const now = clauseList(trees, change.new_ids)
  const title = `${shortIds(change.old_ids)} → ${shortIds(change.new_ids)}`
  if (old !== null && old === now && !change.labels.includes('MOVED')) return { text: old, title }
  const side = (s: string | null, name: string) => s ?? `— (không có ở ${name.toLowerCase()})`
  return { text: `${side(old, SIDE_NAME.old)} → ${side(now, SIDE_NAME.new)}`, title }
}

function touches(change: ChangeView, id: string): boolean {
  return [...change.old_ids, ...change.new_ids].some((x) => x === id || x.startsWith(`${id}/`))
}

export type NodeTarget = Extract<RefTarget, { kind: 'node' }>

/** Spans to mark in each pane for a node target: the node on its side, the related changes' spans on the other. */
export function nodeTargetSpans(changes: ChangeView[], target: NodeTarget): Record<Side, [number, number][]> {
  const out: Record<Side, [number, number][]> = { old: [], new: [] }
  if (target.side === null) return out
  const other: Side = target.side === 'old' ? 'new' : 'old'
  if (target.node) out[target.side] = [target.node.span]
  out[other] = target.related.flatMap((i) => changes[i].spans[other])
  return out
}

/** A change on exactly this id wins; otherwise the node, with the changes on it or inside it. */
export function resolveRef(trees: Trees, changes: ChangeView[], id: string): RefTarget {
  const index = changes.findIndex((c) => c.old_ids.includes(id) || c.new_ids.includes(id))
  if (index >= 0) return { kind: 'change', index }
  const related: number[] = []
  changes.forEach((c, i) => {
    if (touches(c, id)) related.push(i)
  })
  return { kind: 'node', id, side: refSide(id), node: findNode(trees, id), related }
}
