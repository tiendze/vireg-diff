import { displaySpan, utf16Offsets, type TextSpan } from './highlight'

type Token = { text: string; span: TextSpan; region: number }
const MAX_CELLS = 1_000_000

function tokenize(text: string, spans: TextSpan[]): Token[] {
  const offsets = utf16Offsets(text)
  const regions: TextSpan[] = []
  for (const [start, end] of [...spans].sort((a, b) => a[0] - b[0])) {
    if (!displaySpan(offsets, [start, end])) continue
    const last = regions.at(-1)
    if (last && start < last[1]) last[1] = Math.max(last[1], end)
    else regions.push([start, end])
  }
  return regions.flatMap(([start, end], region) => {
    let position = start
    const tokens: Token[] = []
    for (const match of text.slice(offsets[start], offsets[end]).matchAll(/[\p{L}\p{M}\p{N}]+|\s+|[^\s]/gu)) {
      const entry = match[0]
      const next = position + [...entry].length
      if (entry.trim()) tokens.push({ text: entry, span: [position, next], region })
      position = next
    }
    return tokens
  })
}

function collect(tokens: Token[], matched: Set<number>): TextSpan[] {
  const spans: TextSpan[] = []
  let previous: Token | null = null
  tokens.forEach((token, index) => {
    if (matched.has(index)) {
      previous = null
      return
    }
    const last = spans.at(-1)
    if (last && previous?.region === token.region) last[1] = token.span[1]
    else spans.push([...token.span])
    previous = token
  })
  return spans
}

/** Compare the members in document order, retaining spans in each original source. */
export function compareText(oldText: string, newText: string, oldSpans: TextSpan[], newSpans: TextSpan[]) {
  const old = tokenize(oldText, oldSpans)
  const now = tokenize(newText, newSpans)
  const keptOld = new Set<number>()
  const keptNew = new Set<number>()
  const keep = (i: number, j: number) => { keptOld.add(i); keptNew.add(j) }
  let start = 0
  let endOld = old.length
  let endNew = now.length
  while (start < Math.min(endOld, endNew) && old[start].text === now[start].text) {
    keep(start, start)
    start++
  }
  while (endOld > start && endNew > start && old[endOld - 1].text === now[endNew - 1].text) {
    keep(--endOld, --endNew)
  }
  const width = endNew - start + 1
  const cells = (endOld - start + 1) * width
  const coarse = endOld > start && endNew > start && cells > MAX_CELLS
  if (endOld > start && endNew > start && !coarse) {
    const lengths = new Uint32Array(cells)
    const at = (i: number, j: number) => (i - start) * width + j - start
    for (let i = endOld - 1; i >= start; i--) {
      for (let j = endNew - 1; j >= start; j--) {
        lengths[at(i, j)] = old[i].text === now[j].text
          ? 1 + lengths[at(i + 1, j + 1)]
          : Math.max(lengths[at(i + 1, j)], lengths[at(i, j + 1)])
      }
    }
    for (let i = start, j = start; i < endOld && j < endNew;) {
      if (old[i].text === now[j].text) keep(i++, j++)
      else if (lengths[at(i + 1, j)] >= lengths[at(i, j + 1)]) i++
      else j++
    }
  }
  return { old: collect(old, keptOld), new: collect(now, keptNew), coarse }
}
