import { Fragment, useEffect, useMemo, useRef } from 'react'
import { segments } from '../utils/highlight'

type Props = {
  title: string
  text: string
  spans: [number, number][]
  /** null when nothing is selected; a new value on every selection makes the pane scroll to its first mark */
  scrollKey: number | null
  /** shown in the header when a change is selected but has nothing on this side */
  note: string | null
}

/** Full text of one version, with the selected change's spans marked. */
export function DocPane({ title, text, spans, scrollKey, note }: Props) {
  const box = useRef<HTMLDivElement>(null)
  const firstMark = useRef<HTMLElement>(null)
  const segs = useMemo(() => segments(text, spans), [text, spans])
  const first = segs.findIndex((s) => s.marked)

  useEffect(() => {
    const container = box.current
    const mark = firstMark.current
    if (scrollKey === null || !container || !mark) return
    const c = container.getBoundingClientRect()
    const m = mark.getBoundingClientRect()
    const top = m.top - c.top + container.scrollTop
    // centre the mark; a mark taller than the pane starts near its top instead
    const target = m.height > c.height - 96 ? top - 48 : top - (c.height - m.height) / 2
    const reduce = window.matchMedia('(prefers-reduced-motion: reduce)').matches
    container.scrollTo({ top: Math.max(0, target), behavior: reduce ? 'auto' : 'smooth' })
  }, [scrollKey, segs])

  return (
    <section aria-label={title} className="flex min-h-0 min-w-0 flex-col">
      <header className="flex shrink-0 flex-wrap items-baseline gap-x-3 gap-y-1 border-b border-border bg-card px-4 py-2">
        <h2 className="text-sm font-semibold">{title}</h2>
        {note && <p className="text-xs text-muted-foreground">{note}</p>}
      </header>
      <div
        ref={box}
        tabIndex={0}
        aria-label={`Toàn văn ${title.toLowerCase()}`}
        className="relative min-h-0 flex-1 overflow-y-auto bg-card focus-visible:outline-2 focus-visible:-outline-offset-2 focus-visible:outline-ring"
      >
        <div className="mx-auto max-w-prose px-6 py-4 text-base leading-relaxed whitespace-pre-wrap [overflow-wrap:anywhere]">
          {segs.map((s, i) =>
            s.marked ? (
              <mark
                key={i}
                ref={i === first ? firstMark : undefined}
                className="rounded-sm bg-mark-active text-foreground underline decoration-mark-edge decoration-2 underline-offset-2 [box-decoration-break:clone]"
              >
                {s.text}
              </mark>
            ) : (
              <Fragment key={i}>{s.text}</Fragment>
            ),
          )}
        </div>
      </div>
    </section>
  )
}
