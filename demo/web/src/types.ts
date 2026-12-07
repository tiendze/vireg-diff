// Mirrors the bundle built by demo/bundle.py (and demo/runner.py for steps).

export const LABELS = [
  'ADDED',
  'DELETED',
  'MOVED',
  'REWORDED',
  'MODIFIED_NUMBER',
  'MODIFIED_CONDITION',
  'MODIFIED_SCOPE',
  'MODIFIED_OBLIGATION',
  'MODIFIED_DEADLINE',
  'UNCHANGED',
] as const

export type Label = (typeof LABELS)[number]

export type Side = 'old' | 'new'

export type Level = 'chuong' | 'dieu' | 'khoan' | 'diem'

export type NodeView = {
  id: string
  level: Level
  number: string
  title: string
  span: [number, number]
}

export type TreeView = {
  text: string
  nodes: NodeView[]
}

export type CitationView = {
  side: Side
  node_id: string
  quote: string
  /** -1 when the quote could not be located */
  char_start: number
  char_end: number
}

export type ChangeView = {
  pair_id: string
  old_ids: string[]
  new_ids: string[]
  labels: Label[]
  indirect: boolean
  via_refs: string[]
  explanation: string
  citations: CitationView[]
  verify_notes: string[]
  /** set when the LLM output failed the schema */
  error: string | null
  method: string
  spans: { old: [number, number][]; new: [number, number][] }
}

export type Step = {
  name: string
  detail: string
}

export type Bundle = {
  config: string
  doc_pair: string
  source: 'verified' | 'changes' | 'upload'
  old: TreeView
  new: TreeView
  changes: ChangeView[]
  steps?: Step[]
}

export type RunInfo = {
  config: string
  doc_pairs: string[]
}
