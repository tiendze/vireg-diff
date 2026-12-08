import { useEffect, useMemo, useRef, useState, type CSSProperties } from 'react'
import { SIDE_NAME } from '../styles'
import type { Bundle, Side } from '../types'
import {
  DEFAULT_LAYOUT,
  LIST_MAX,
  LIST_MIN_REM,
  PANES_MAX,
  PANES_MIN,
  ROWS_MAX,
  ROWS_MIN,
  clamp,
  listMinPercent,
  loadLayout,
  saveLayout,
  type Layout,
} from '../utils/layout'
import { nodeTargetSpans, resolveRef, type NodeTarget } from '../utils/refs'
import { ChangeDetail } from './ChangeDetail'
import { ChangeList } from './ChangeList'
import { DocPane } from './DocPane'
import { RefDetail } from './RefDetail'
import { Splitter } from './Splitter'
import { StepList } from './UploadPanel'

const NO_SPANS: [number, number][] = []

/** What the panes and the detail show: a change, or a referenced clause no change covers exactly. */
type Focus = { kind: 'change'; index: number } | { kind: 'node'; target: NodeTarget }

type View = {
  key: string
  focus: Focus
  /** the change to return to after following a reference (one level) */
  back: number | null
  /** counts every navigation, so clicking the same change again scrolls the panes back to it */
  clicks: number
  /** set after a jump or "Quay lại": move keyboard focus into the detail */
  focusDetail: boolean
}

export function Viewer({ bundle, bundleKey }: { bundle: Bundle; bundleKey: string }) {
  const [view, setView] = useState<View | null>(null)
  const current = view?.key === bundleKey ? view : null
  const focus = current?.focus ?? null
  const selected = focus?.kind === 'change' ? focus.index : null
  const change = selected === null ? null : bundle.changes[selected]
  const target = focus?.kind === 'node' ? focus.target : null
  const back = current?.back ?? null
  const detailRef = useRef<HTMLDivElement>(null)
  const gridRef = useRef<HTMLDivElement>(null)
  const panesRef = useRef<HTMLDivElement>(null)
  const [layout, setLayout] = useState<Layout>(loadLayout)
  // the viewer width and the default list width (18rem, 21rem from xl), for the list splitter's limits
  const [box, setBox] = useState({ width: 0, rem: 16, listDefault: 0 })

  useEffect(() => saveLayout(layout), [layout])

  useEffect(() => {
    const el = gridRef.current
    if (!el || typeof ResizeObserver === 'undefined') return
    const measure = () => {
      const rem = parseFloat(getComputedStyle(document.documentElement).fontSize) || 16
      const xl = window.matchMedia?.('(min-width: 80rem)').matches ?? false
      setBox({ width: el.clientWidth, rem, listDefault: (xl ? 21 : 18) * rem })
    }
    const observer = new ResizeObserver(measure)
    observer.observe(el)
    return () => observer.disconnect()
  }, [])

  // after a jump, focus "Quay lại thay đổi trước" if it is there, else the detail heading; the panes must not scroll
  useEffect(() => {
    if (!current?.focusDetail) return
    const el = detailRef.current?.querySelector<HTMLElement>('[data-detail-back]') ?? detailRef.current?.querySelector<HTMLElement>('[data-detail-heading]')
    el?.focus({ preventScroll: true })
  }, [current])

  // one array per navigation, so the panes do not rescroll on unrelated renders
  const spans = useMemo(() => {
    if (focus?.kind === 'node') return nodeTargetSpans(bundle.changes, focus.target)
    const c = focus?.kind === 'change' ? bundle.changes[focus.index] : null
    return { old: c?.spans.old ?? NO_SPANS, new: c?.spans.new ?? NO_SPANS }
  }, [bundle, focus])

  function go(next: Focus, backTo: number | null, focusDetail = false) {
    setView({ key: bundleKey, focus: next, back: backTo, clicks: (view?.clicks ?? 0) + 1, focusDetail })
  }

  function followRef(id: string) {
    const t = resolveRef(bundle, bundle.changes, id)
    go(t.kind === 'change' ? { kind: 'change', index: t.index } : { kind: 'node', target: t }, selected ?? back, true)
  }

  const goBack = back === null ? undefined : () => go({ kind: 'change', index: back }, null, true)

  function note(side: Side): string | null {
    if (target) {
      if (side === target.side && target.node === null) return 'Không tìm thấy điều khoản này trong văn bản.'
      if (side !== target.side && spans[side].length === 0) return `Không có thay đổi liên quan ở ${SIDE_NAME[side].toLowerCase()}.`
      return null
    }
    if (!change || change.spans[side].length > 0) return null
    return `Thay đổi này không có đoạn tương ứng ở ${SIDE_NAME[side].toLowerCase()}.`
  }

  const scrollKey = current === null ? null : current.clicks

  const listMin = listMinPercent(box.width, box.rem)
  const listValue = clamp(layout.list ?? (box.width > 0 ? (box.listDefault / box.width) * 100 : 0), listMin, LIST_MAX)
  // percentages in a grid track resolve against the grid, so the clamp holds after a window resize too
  const columns: CSSProperties | undefined =
    layout.list === null ? undefined : { gridTemplateColumns: `clamp(${LIST_MIN_REM}rem, ${layout.list}%, ${LIST_MAX}%) 1px minmax(0,1fr)` }
  const set = (patch: Partial<Layout>) => setLayout((l) => ({ ...l, ...patch }))

  return (
    <>
      {bundle.steps && (
        <div className="shrink-0 border-b border-border bg-card px-6 py-2">
          <StepList steps={bundle.steps} />
        </div>
      )}
      <div
        ref={gridRef}
        style={columns}
        className="grid min-h-0 flex-1 grid-cols-[18rem_1px_minmax(0,1fr)] xl:grid-cols-[21rem_1px_minmax(0,1fr)]"
      >
        <ChangeList
          key={bundleKey}
          changes={bundle.changes}
          trees={bundle}
          selected={selected}
          onSelect={(index) => go({ kind: 'change', index }, null)}
        />
        <Splitter
          orientation="vertical"
          label="Độ rộng danh sách thay đổi"
          value={listValue}
          min={listMin}
          max={LIST_MAX}
          onChange={(list) => set({ list })}
          onReset={() => set({ list: DEFAULT_LAYOUT.list })}
          container={gridRef}
        />
        <div
          ref={detailRef}
          style={{ gridTemplateRows: `minmax(0,${layout.rows}fr) 1px minmax(0,${100 - layout.rows}fr)` }}
          className="grid min-h-0 min-w-0"
        >
          <div
            ref={panesRef}
            style={{ gridTemplateColumns: `minmax(0,${layout.panes}fr) 1px minmax(0,${100 - layout.panes}fr)` }}
            className="grid min-h-0"
          >
            <DocPane title={SIDE_NAME.old} text={bundle.old.text} spans={spans.old} scrollKey={scrollKey} note={note('old')} />
            <Splitter
              orientation="vertical"
              label={`Độ rộng ${SIDE_NAME.old.toLowerCase()} và ${SIDE_NAME.new.toLowerCase()}`}
              value={layout.panes}
              min={PANES_MIN}
              max={PANES_MAX}
              onChange={(panes) => set({ panes })}
              onReset={() => set({ panes: DEFAULT_LAYOUT.panes })}
              container={panesRef}
            />
            <DocPane title={SIDE_NAME.new} text={bundle.new.text} spans={spans.new} scrollKey={scrollKey} note={note('new')} />
          </div>
          <Splitter
            orientation="horizontal"
            label="Chiều cao văn bản và chi tiết"
            value={layout.rows}
            min={ROWS_MIN}
            max={ROWS_MAX}
            onChange={(rows) => set({ rows })}
            onReset={() => set({ rows: DEFAULT_LAYOUT.rows })}
            container={detailRef}
          />
          {target ? (
            <RefDetail
              target={target}
              trees={bundle}
              changes={bundle.changes}
              onSelect={(index) => go({ kind: 'change', index }, back, true)}
              onBack={goBack}
            />
          ) : (
            <ChangeDetail change={change} trees={bundle} onFollowRef={followRef} onBack={goBack} />
          )}
        </div>
      </div>
    </>
  )
}
