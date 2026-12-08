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

// Raw clause ids the model copies from its input: d16, d18/k2, d3/k1/a, d16/k2_2,
// d29a, optionally prefixed "old:" / "new:" and optionally wrapped in [brackets].
// A leading "Điều" / "Khoản" / "node" ... right before the id is dropped as redundant.
const LEAD = String.raw`(?:(?:[Đđ]iều khoản|[Đđ]iều|[Kk]hoản|[Đđ]iểm|[Nn]ode|[Nn]út) +)?`
const CLAUSE_ID = String.raw`(?:(old|new):)?d(\d+[a-z]?)(?:/k(\d+)(?:_\d+)?(?:/(\p{Ll}))?)?`
const ID_RE = new RegExp(
  String.raw`(?<![\p{L}\d_:/])${LEAD}(\[)?${CLAUSE_ID}(\])?(?![\p{L}\d_]|/[\p{L}\d]|\.\d)`,
  'gu',
)

/** Show raw clause ids (d18/k2, new:d3/k1/a) as Vietnamese names ("Khoản 2 Điều 18"); display only. */
export function humanizeIds(text: string): string {
  try {
    return text.replace(
      ID_RE,
      (_m, open: string | undefined, side: string | undefined, dieu: string, khoan?: string, diem?: string, close?: string) => {
        let name = `Điều ${dieu}`
        if (khoan !== undefined) name = `Khoản ${khoan} ${name}`
        if (diem !== undefined) name = `Điểm ${diem} ${name}`
        if (side) name += side === 'old' ? ' (bản cũ)' : ' (bản mới)'
        // A lone bracket is not an id wrapper: keep it.
        return (open && !close ? open : '') + name + (close && !open ? close : '')
      },
    )
  } catch {
    return text
  }
}

/** Hide model-invented "Lx → LABEL" markers, then show clause ids by name; text with neither is returned unchanged. */
export function cleanExplanation(text: string): string {
  return humanizeIds(stripLabelMarkers(text))
}

function stripLabelMarkers(text: string): string {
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
