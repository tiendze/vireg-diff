// Qwen 7B sometimes writes its own "L4 → SCOPE" markers into the explanation.
// They point at nothing the user can see, so we hide them on display only.

const REF = String.raw`L\d[\p{Ll}\d]*(?:\.[\p{Ll}\d]+)*(?:/[\p{L}\d.]*[\p{L}\d])?`
const ITEM = String.raw`(?:${REF}|[A-Z][A-Z_]+(?![\p{L}\d]))`
const ARROW = String.raw` ?(?:→|->) ?`
const MARKER = String.raw`(?<![\p{L}\d])${REF}(?:, ${REF})*${ARROW}${ITEM}(?:(?:${ARROW}|, | và )${ITEM})*`

const hasMarker = (s: string) => new RegExp(MARKER, 'u').test(s)
const stripMarkers = (s: string) => s.replace(new RegExp(MARKER, 'gu'), '')

/** Collapse leftover separator runs and trim separators at both ends. */
function tidyInner(s: string): string {
  return s
    .replace(/([,;:])(?:\s*[,;:])+/g, '$1')
    .replace(/[ \t]{2,}/g, ' ')
    .replace(/^[\s,;:\-–]+/, '')
    .replace(/[\s,;:\-–]+$/, '')
}

/** Hide model-invented "Lx → LABEL" markers; text without markers is returned unchanged. */
export function cleanExplanation(text: string): string {
  try {
    if (!hasMarker(text)) return text
    const noParens = text.replace(/\(([^()]*)(\)|$)/g, (whole, inner: string, close: string) => {
      if (!hasMarker(inner)) return whole
      const cleaned = tidyInner(stripMarkers(inner))
      return cleaned === '' ? '' : `(${cleaned}${close}`
    })
    const result = tidyInner(
      stripMarkers(noParens)
        .replace(/\(\s*\)/g, '')
        .replace(/ +([,;.)])/g, '$1')
        .replace(/[ \t]{2,}/g, ' '),
    )
    return result === '' ? text : result
  } catch {
    return text
  }
}
