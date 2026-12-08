import { useEffect, useMemo, useRef, useState } from 'react'
import { SIDE_NAME } from '../styles'
import type { Bundle, Side } from '../types'
import { nodeTargetSpans, resolveRef, type NodeTarget } from '../utils/refs'
import { ChangeDetail } from './ChangeDetail'
import { ChangeList } from './ChangeList'
import { DocPane } from './DocPane'
import { RefDetail } from './RefDetail'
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

  return (
    <>
      {bundle.steps && (
        <div className="shrink-0 border-b border-border bg-card px-6 py-2">
          <StepList steps={bundle.steps} />
        </div>
      )}
      <div className="grid min-h-0 flex-1 grid-cols-[18rem_minmax(0,1fr)] xl:grid-cols-[21rem_minmax(0,1fr)]">
        <ChangeList key={bundleKey} changes={bundle.changes} selected={selected} onSelect={(index) => go({ kind: 'change', index }, null)} />
        <div ref={detailRef} className="grid min-h-0 min-w-0 grid-rows-[minmax(0,3fr)_minmax(0,2fr)]">
          <div className="grid min-h-0 grid-cols-2 divide-x divide-border border-b border-border">
            <DocPane title={SIDE_NAME.old} text={bundle.old.text} spans={spans.old} scrollKey={scrollKey} note={note('old')} />
            <DocPane title={SIDE_NAME.new} text={bundle.new.text} spans={spans.new} scrollKey={scrollKey} note={note('new')} />
          </div>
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
