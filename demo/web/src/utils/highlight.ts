export type Segment = { text: string; marked: boolean }
export type TextSpan = [number, number]

/** Map Python code-point boundaries to JavaScript string indexes. */
export function utf16Offsets(text: string): number[] {
  const offsets = [0]
  let offset = 0
  for (const character of text) {
    offset += character.length
    offsets.push(offset)
  }
  return offsets
}

export function displaySpan(offsets: number[], [start, end]: TextSpan): TextSpan | null {
  if (!Number.isInteger(start) || !Number.isInteger(end) || start < 0 || end <= start || end >= offsets.length) return null
  return [offsets[start], offsets[end]]
}

export function matchesSource(text: string, offsets: number[], span: TextSpan, quote: string): boolean {
  const display = displaySpan(offsets, span)
  return display !== null && text.slice(...display) === quote
}

type Heading = 'chapter' | 'article' | 'clause'
type DocumentSegment = {
  start: number
  text: string
  kind: 'plain' | 'clause' | 'evidence' | 'target' | 'removed' | 'added'
  heading: Heading | null
  target: boolean
}

/** Partition the original string without inserting or normalizing any characters. */
export function documentSegments(
  text: string, offsets: number[], clauses: TextSpan[], evidence: TextSpan[], target?: TextSpan, targetIsEvidence = true,
  diff?: { spans: TextSpan[]; kind: 'removed' | 'added' },
): DocumentSegment[] {
  const convert = (spans: TextSpan[]) => spans.map((span) => displaySpan(offsets, span)).filter((span) => span !== null)
  const clauseSpans = convert(clauses)
  const evidenceSpans = convert(evidence)
  const diffSpans = convert(diff?.spans ?? [])
  const chosen = target ? displaySpan(offsets, target) : null
  const headings: { span: TextSpan; kind: Heading }[] = []
  for (const match of text.matchAll(/^(?:(Chương[ \t]+[IVXLCDM\d]+[^\n]*)|(Điều[ \t]+\d+[^\n]*)|(Khoản[ \t]+\d+[.:]?|\d+[.)])(?=[ \t]))/gimu)) {
    headings.push({ span: [match.index, match.index + match[0].length], kind: match[1] ? 'chapter' : match[2] ? 'article' : 'clause' })
  }
  const cuts = new Set([0, text.length])
  for (const [start, end] of [...clauseSpans, ...evidenceSpans, ...diffSpans, ...(chosen ? [chosen] : []), ...headings.map((heading) => heading.span)]) {
    cuts.add(start)
    cuts.add(end)
  }
  const boundaries = [...cuts].sort((a, b) => a - b)
  const contains = (spans: TextSpan[], position: number) => spans.some(([start, end]) => start <= position && position < end)
  return boundaries.slice(0, -1).map((start, i) => ({
    start,
    text: text.slice(start, boundaries[i + 1]),
    kind: diff && contains(diffSpans, start) ? diff.kind : chosen && contains([chosen], start) ? targetIsEvidence ? 'target' : 'clause' :
      contains(evidenceSpans, start) ? 'evidence' : contains(clauseSpans, start) ? 'clause' : 'plain',
    heading: headings.find(({ span }) => span[0] <= start && start < span[1])?.kind ?? null,
    target: start === chosen?.[0],
  }))
}

/**
 * Split text into consecutive segments, marking the given character spans.
 * Spans outside [0, text.length] or with start >= end are dropped (e.g. -1/-1
 * citations); overlapping and adjacent spans are merged. Joining the segment
 * texts always gives back the original text.
 */
export function segments(text: string, spans: [number, number][]): Segment[] {
  if (text === '') return []
  const valid = spans
    .filter(([s, e]) => s >= 0 && e <= text.length && s < e)
    .sort((a, b) => a[0] - b[0])
  const merged: [number, number][] = []
  for (const [s, e] of valid) {
    const last = merged[merged.length - 1]
    if (last && s <= last[1]) last[1] = Math.max(last[1], e)
    else merged.push([s, e])
  }
  const out: Segment[] = []
  let pos = 0
  for (const [s, e] of merged) {
    if (s > pos) out.push({ text: text.slice(pos, s), marked: false })
    out.push({ text: text.slice(s, e), marked: true })
    pos = e
  }
  if (pos < text.length) out.push({ text: text.slice(pos), marked: false })
  return out
}
