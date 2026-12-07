export type Segment = { text: string; marked: boolean }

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
