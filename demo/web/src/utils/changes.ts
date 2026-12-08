import type { ChangeView, Label } from '../types'

/** Bucket for a change whose labels list is empty (always shown as an error). */
export const NO_LABEL = 'NO_LABEL'

export type LabelKey = Label | typeof NO_LABEL

export function primaryLabel(change: ChangeView): LabelKey {
  return change.labels[0] ?? NO_LABEL
}

/** Plain UNCHANGED changes are hidden by default; indirect or failed ones never are. */
export function isHiddenByDefault(change: ChangeView): boolean {
  return change.labels[0] === 'UNCHANGED' && !change.indirect && change.error === null
}

/** Number of changes per primary label. */
export function labelCounts(changes: ChangeView[]): Map<LabelKey, number> {
  const counts = new Map<LabelKey, number>()
  for (const c of changes) {
    const key = primaryLabel(c)
    counts.set(key, (counts.get(key) ?? 0) + 1)
  }
  return counts
}

export type IndexedChange = { change: ChangeView; index: number }

/**
 * Changes to list, with their index in the bundle (pair_id is not always unique).
 * An empty selection means every label. hideUnchanged drops the changes hidden by
 * default, unless the user picked UNCHANGED explicitly. A change with an error or with
 * no label is never filtered out, whatever labels are picked.
 */
export function filterChanges(
  changes: ChangeView[],
  selected: ReadonlySet<LabelKey>,
  hideUnchanged: boolean,
): IndexedChange[] {
  const hide = hideUnchanged && !selected.has('UNCHANGED')
  const out: IndexedChange[] = []
  changes.forEach((change, index) => {
    const alwaysShown = change.error !== null || primaryLabel(change) === NO_LABEL
    if (!alwaysShown && selected.size > 0 && !selected.has(primaryLabel(change))) return
    if (hide && isHiddenByDefault(change)) return
    out.push({ change, index })
  })
  return out
}

const NODE_ID = /^[^@]+@(old|new)\/(.+)$/

/** "p1@old/d3/k1" -> "d3/k1", or "old:d3/k1" with withSide. Unknown ids come back as is. */
export function shortId(id: string, withSide = false): string {
  const m = NODE_ID.exec(id)
  if (!m) return id
  return withSide ? `${m[1]}:${m[2]}` : m[2]
}
