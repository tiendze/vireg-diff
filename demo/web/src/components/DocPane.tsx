import { useEffect, useMemo, useRef } from 'react'
import { documentSegments, utf16Offsets, type TextSpan } from '../utils/highlight'
import type { Side } from '../types'

type Props = {
  title: string
  name?: string
  side?: Side
  text: string
  spans: [number, number][]
  evidence?: TextSpan[]
  target?: TextSpan
  targetIsEvidence?: boolean
  diff?: { spans: TextSpan[]; kind: 'removed' | 'added' }
  suppressScroll?: boolean
  /** null when nothing is selected; a new value on every selection makes the pane scroll to its first mark */
  scrollKey: number | null
  /** shown in the header when a change is selected but has nothing on this side */
  note: string | null
}

/** Full text of one version, with the selected change's spans marked. */
const NO_EVIDENCE: TextSpan[] = []
const measurements = new Set<() => () => void>()
let measureFrame: number | null = null

function scheduleScroll(measure: () => () => void) {
  measurements.add(measure)
  measureFrame ??= requestAnimationFrame(() => {
    measureFrame = null
    const writes = [...measurements].map((read) => read())
    measurements.clear()
    writes.forEach((write) => write())
  })
  return () => { measurements.delete(measure) }
}

const HEADING = { chapter: 'font-bold text-primary', article: 'font-bold', clause: 'font-semibold' }
const MARK = {
  clause: 'bg-primary-soft text-foreground',
  evidence: 'bg-mark text-foreground underline decoration-mark-edge',
  target: 'bg-mark-active text-foreground underline decoration-mark-edge decoration-2',
  removed: 'bg-label-deleted-bg text-label-deleted-fg line-through',
  added: 'bg-label-added-bg text-label-added-fg underline decoration-label-added-edge',
}

export function DocPane({ title, name, side, text, spans, evidence = NO_EVIDENCE, target, targetIsEvidence = true, diff, suppressScroll, scrollKey, note }: Props) {
  const box = useRef<HTMLDivElement>(null)
  const firstMark = useRef<HTMLElement>(null)
  const offsets = useMemo(() => utf16Offsets(text), [text])
  const diffSpans = diff?.spans
  const diffKind = diff?.kind
  const segs = useMemo(() => documentSegments(text, offsets, spans, evidence, target, targetIsEvidence,
    diffSpans && diffKind ? { spans: diffSpans, kind: diffKind } : undefined),
  [text, offsets, spans, evidence, target, targetIsEvidence, diffSpans, diffKind])
  const first = target ? segs.findIndex((s) => s.target) : segs.findIndex((s) => s.kind !== 'plain')

  useEffect(() => {
    const container = box.current
    const mark = firstMark.current
    if (suppressScroll || scrollKey === null || !container || !mark) return
    return scheduleScroll(() => {
      const c = container.getBoundingClientRect()
      const m = mark.getBoundingClientRect()
      const top = m.top - c.top + container.scrollTop
      const target = m.height > c.height - 96 ? top - 48 : top - (c.height - m.height) / 2
      const reduce = window.matchMedia('(prefers-reduced-motion: reduce)').matches
      return () => container.scrollTo({ top: Math.max(0, target), behavior: reduce ? 'auto' : 'smooth' })
    })
  }, [scrollKey, segs, suppressScroll])

  return (
    <section aria-label={title} className="flex min-h-0 min-w-0 flex-col">
      <header className="flex shrink-0 flex-wrap items-baseline gap-x-3 gap-y-1 border-b border-border bg-muted px-4 py-2">
        <h2 className="text-sm font-semibold">{title}</h2>
        {name && <p className="text-xs font-medium text-muted-foreground">{name}</p>}
        {note && <p className="text-xs text-muted-foreground">{note}</p>}
      </header>
      <div
        ref={box}
        data-scroll-side={side}
        tabIndex={0}
        aria-label={`Toàn văn ${title.toLowerCase()}`}
        className="relative min-h-0 flex-1 overflow-y-auto bg-card focus-visible:outline-2 focus-visible:-outline-offset-2 focus-visible:outline-ring"
      >
        <div data-document-text className="mx-auto max-w-prose px-5 py-4 text-[0.9375rem] leading-[1.75] whitespace-pre-wrap [overflow-wrap:anywhere] 2xl:px-7 2xl:text-base">
          {segs.map((s, i) =>
            s.kind !== 'plain' ? (
              <mark
                key={s.start}
                ref={i === first ? firstMark : undefined}
                data-highlight={s.kind}
                data-scroll-target={s.target ? '' : undefined}
                className={`rounded-sm underline-offset-2 [box-decoration-break:clone] ${MARK[s.kind]} ${s.heading ? HEADING[s.heading] : ''}`}
              >
                {s.text}
              </mark>
            ) : (
              <span key={s.start} className={s.heading ? HEADING[s.heading] : undefined}>{s.text}</span>
            ),
          )}
        </div>
      </div>
    </section>
  )
}
