import { LABELS, type Bundle, type ChangeView, type CitationView, type NodeView, type RunInfo, type Step, type TreeView } from './types'

function record(value: unknown): value is Record<string, unknown> {
  return typeof value === 'object' && value !== null && !Array.isArray(value)
}

function str(value: unknown): value is string {
  return typeof value === 'string'
}

function list<T>(value: unknown, item: (value: unknown) => value is T): value is T[] {
  return Array.isArray(value) && value.every(item)
}

function span(value: unknown): value is [number, number] {
  return Array.isArray(value) && value.length === 2 && value.every(Number.isSafeInteger) &&
    value[0] >= 0 && value[0] <= value[1]
}

function node(value: unknown): value is NodeView {
  return record(value) && str(value.id) && str(value.number) && str(value.title) &&
    ['chuong', 'dieu', 'khoan', 'diem'].some((level) => level === value.level) && span(value.span)
}

function tree(value: unknown): value is TreeView {
  if (!record(value) || !str(value.text) || !list(value.nodes, node)) return false
  // Upper bound without allocating another copy of the source. The renderer still checks code-point boundaries.
  const upper = value.text.length
  return value.nodes.every((entry) => entry.span[1] <= upper) &&
    new Set(value.nodes.map((entry) => entry.id)).size === value.nodes.length
}

function citation(value: unknown): value is CitationView {
  // Invalid locations and unmatched quotes belong in the evidence review interface.
  return record(value) && (value.side === 'old' || value.side === 'new') &&
    str(value.node_id) && str(value.quote) && Number.isSafeInteger(value.char_start) && Number.isSafeInteger(value.char_end)
}

function change(value: unknown): value is ChangeView {
  return record(value) && str(value.pair_id) && list(value.old_ids, str) && list(value.new_ids, str) &&
    Array.isArray(value.labels) && value.labels.every((label: unknown) => LABELS.some((known) => label === known)) &&
    typeof value.indirect === 'boolean' && list(value.via_refs, str) && str(value.explanation) &&
    list(value.citations, citation) && list(value.verify_notes, str) && (value.error === null || str(value.error)) &&
    str(value.method) && record(value.spans) && list(value.spans.old, span) && list(value.spans.new, span)
}

function step(value: unknown): value is Step {
  return record(value) && str(value.name) && str(value.detail)
}

export function isBundle(value: unknown): value is Bundle {
  return record(value) && str(value.config) && str(value.doc_pair) &&
    (value.source === 'verified' || value.source === 'changes' || value.source === 'upload') &&
    tree(value.old) && tree(value.new) && list(value.changes, change) &&
    (value.steps === undefined || list(value.steps, step))
}

export function isReplay(value: unknown): value is Bundle & { steps: Step[] } {
  return isBundle(value) && value.source === 'upload' && value.steps !== undefined
}

export function isRunList(value: unknown): value is RunInfo[] {
  return Array.isArray(value) && value.every((run: unknown) => record(run) && str(run.config) &&
    list(run.doc_pairs, str) && run.doc_pairs.length > 0)
}
