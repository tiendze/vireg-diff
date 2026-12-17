import { useCallback, useEffect, useMemo, useRef, useState, type CSSProperties } from 'react'
import { SIDE_NAME } from '../styles'
import type { Bundle, CitationView, Side } from '../types'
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
import { findNode, nodeIndex, refSide, resolveRef, type NodeTarget } from '../utils/refs'
import { matchesSource, utf16Offsets, type TextSpan } from '../utils/highlight'
import { compareText } from '../utils/textDiff'
import type { DashboardFilter } from '../utils/changes'
import { useAlignedScroll } from '../utils/alignedScroll'
import { documentNames } from '../utils/documentMetadata'
import { ChangeDetail } from './ChangeDetail'
import { BundleOverview } from './BundleOverview'
import { ChangeList } from './ChangeList'
import { DocPane } from './DocPane'
import { RefDetail } from './RefDetail'
import { Splitter } from './Splitter'
import { StepList } from './UploadPanel'
import { ExportReport } from './ExportReport'

const NO_SPANS: [number, number][] = []

function locatedCitation(bundle: Bundle, offsets: Record<Side, number[]>, citation: CitationView): TextSpan | null {
  const span: TextSpan = [citation.char_start, citation.char_end]
  return matchesSource(bundle[citation.side].text, offsets[citation.side], span, citation.quote) ? span : null
}

/** What the panes and the detail show: a change, or a referenced clause no change covers exactly. */
type Focus = { kind: 'change'; index: number } | { kind: 'node'; target: NodeTarget }
type ReadingMode = 'clause' | 'evidence' | 'diff'
type Jump = { side: Side; span: TextSpan; kind: 'citation' | 'member' }
type Destination = { focus: Focus; jump?: Jump }
type HistoryEntry = Destination & { mode: ReadingMode; tab: number }

type View = Destination & {
  key: string
  history: HistoryEntry[]
  /** counts every navigation, so clicking the same change again scrolls the panes back to it */
  clicks: number
  /** set after a jump or "Quay lại": move keyboard focus into the detail */
  focusDetail: boolean
}

const MODES = [
  ['clause', 'Điều khoản', 'bg-primary-soft'],
  ['evidence', 'Bằng chứng', 'bg-mark'],
  ['diff', 'Khác biệt câu chữ', 'bg-muted'],
] as const

type Props = {
  bundle: Bundle
  bundleKey: string
  initialIndex?: number | null
  initialNode?: string | null
  onLocation?: (index: number | null, node?: string) => void
}

export function Viewer({ bundle, bundleKey, initialIndex, initialNode, onLocation }: Props) {
  const [view, setView] = useState<View | null>(() => {
    const base = { key: bundleKey, history: [], clicks: 1, focusDetail: false }
    if (initialIndex != null && bundle.changes[initialIndex]) return { ...base, focus: { kind: 'change', index: initialIndex } }
    if (!initialNode || !findNode(bundle, initialNode)) return null
    const ref = resolveRef(bundle, bundle.changes, initialNode)
    return { ...base, focus: ref.kind === 'change' ? { kind: 'change', index: ref.index } : { kind: 'node', target: ref } }
  })
  const current = view?.key === bundleKey ? view : null
  const focus = current?.focus ?? null
  const selected = focus?.kind === 'change' ? focus.index : null
  const change = selected === null ? null : bundle.changes[selected]
  const target = focus?.kind === 'node' ? focus.target : null
  const [mode, setMode] = useState<ReadingMode>('evidence')
  const [tab, setTab] = useState(0)
  const [filterState, setFilterState] = useState<{ key: string; group: DashboardFilter | null } | null>(null)
  const dashboard = filterState?.key === bundleKey ? filterState.group : null
  const setDashboard = (group: DashboardFilter | null) => setFilterState({ key: bundleKey, group })
  const detailRef = useRef<HTMLDivElement>(null)
  const gridRef = useRef<HTMLDivElement>(null)
  const panesRef = useRef<HTMLDivElement>(null)
  const [layout, setLayout] = useState<Layout>(loadLayout)
  const [collapsed, setCollapsed] = useState(false)
  const [sync, setSync] = useState(false)
  const resetScrollSync = useAlignedScroll(panesRef, bundle, sync)
  const names = documentNames(bundle.doc_pair)
  const [visibleState, setVisibleState] = useState<{ key: string; indices: number[] } | null>(null)
  const onVisible = useCallback((indices: number[]) => setVisibleState({ key: bundleKey, indices }), [bundleKey])
  const offsets = useMemo(() => ({
    old: utf16Offsets(bundle.old.text),
    new: utf16Offsets(bundle.new.text),
  }), [bundle.old.text, bundle.new.text])
  const nodes = useMemo(() => ({
    old: nodeIndex(bundle.old),
    new: nodeIndex(bundle.new),
  }), [bundle.old, bundle.new])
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
    const forSide = (side: Side, ids: string[]) => ids.flatMap((id) => {
      const node = nodes[side].get(id)
      return node ? [node.span] : []
    })
    if (!target) return {
      old: change ? forSide('old', change.old_ids) : NO_SPANS,
      new: change ? forSide('new', change.new_ids) : NO_SPANS,
    }
    const out: Record<Side, TextSpan[]> = { old: [], new: [] }
    if (target.side === null) return out
    const other = target.side === 'old' ? 'new' : 'old'
    if (target.node) out[target.side] = [target.node.span]
    out[other] = forSide(other, target.related.flatMap((i) => bundle.changes[i][other === 'old' ? 'old_ids' : 'new_ids']))
    return out
  }, [bundle.changes, change, nodes, target])

  const evidence = useMemo(() => {
    const out: Record<Side, TextSpan[]> = { old: [], new: [] }
    const citations = change?.citations ?? target?.related.flatMap((i) => bundle.changes[i].citations) ?? []
    for (const citation of citations) {
      if (target?.side === citation.side) continue
      const span = locatedCitation(bundle, offsets, citation)
      if (span) out[citation.side].push(span)
    }
    return out
  }, [bundle, change, offsets, target])

  const diff = useMemo(() => mode === 'diff' && change
    ? compareText(bundle.old.text, bundle.new.text, spans.old, spans.new) : null,
  [bundle.old.text, bundle.new.text, change, mode, spans])
  const visibleJump = current?.jump?.kind === 'citation' && mode !== 'evidence' ? undefined : current?.jump

  function go(next: Focus, focusDetail = false, jump?: Jump) {
    resetScrollSync()
    const history = current?.history ?? []
    const sameFocus = current?.focus.kind === 'change' && next.kind === 'change' && current.focus.index === next.index
    const previousJump = current?.jump
    const sameJump = jump === previousJump || (!!jump && !!previousJump &&
      jump.side === previousJump.side && jump.kind === previousJump.kind &&
      jump.span[0] === previousJump.span[0] && jump.span[1] === previousJump.span[1])
    const nextHistory = current && !(sameFocus && sameJump)
      ? [...history, { focus: current.focus, jump: previousJump, mode, tab }] : history
    setView({ key: bundleKey, focus: next, history: nextHistory, clicks: (view?.clicks ?? 0) + 1, focusDetail, jump })
    onLocation?.(next.kind === 'change' ? next.index : null, next.kind === 'node' ? next.target.id : undefined)
  }

  function canJump(citation: CitationView) {
    return locatedCitation(bundle, offsets, citation) !== null
  }

  function jumpTo(side: Side, span: TextSpan, kind: Jump['kind']) {
    if (!focus) return
    go(focus, false, { side, span, kind })
    if (kind === 'citation') setMode('evidence')
  }

  function followRef(id: string) {
    const t = resolveRef(bundle, bundle.changes, id)
    const side = refSide(id)
    const node = side ? nodes[side].get(id) : undefined
    if (t.kind === 'change') go({ kind: 'change', index: t.index }, true,
      side && node ? { side, span: node.span, kind: 'member' } : undefined)
    else go({ kind: 'node', target: t }, true)
    setTab(0)
  }

  function goBack() {
    const previous = current?.history.at(-1)
    if (!current || !previous) return
    resetScrollSync()
    setView({
      key: bundleKey, focus: previous.focus, jump: previous.jump, history: current.history.slice(0, -1),
      clicks: current.clicks + 1, focusDetail: true,
    })
    setMode(previous.mode)
    setTab(previous.tab)
    onLocation?.(previous.focus.kind === 'change' ? previous.focus.index : null,
      previous.focus.kind === 'node' ? previous.focus.target.id : undefined)
  }
  const back = current?.history.length ? goBack : undefined

  function note(side: Side): string | null {
    if (target) {
      if (side === target.side && target.node === null) return 'Không tìm thấy điều khoản này trong văn bản.'
      if (side !== target.side && spans[side].length === 0 && evidence[side].length === 0) return `Không có thay đổi liên quan ở ${SIDE_NAME[side].toLowerCase()}.`
      return null
    }
    if (!change || spans[side].length > 0 || evidence[side].length > 0) return null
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
      <BundleOverview bundle={bundle} filter={dashboard} onFilter={setDashboard}>
        <div className="ml-auto flex flex-wrap items-center gap-2 text-xs">
          <div role="group" aria-label="Chế độ tô văn bản" className="flex gap-1">
            {MODES.map(([value, label, color]) => (
              <button key={value} type="button" aria-pressed={mode === value} onClick={() => { resetScrollSync(); setMode(value) }}
                className={`cursor-pointer rounded border border-transparent px-2 py-1 aria-pressed:border-primary aria-pressed:font-semibold ${color}`}>{label}</button>
            ))}
          </div>
          <label className="flex items-center gap-1.5 rounded border border-border bg-card px-2 py-1 font-medium"
            title="Cuộn theo nhóm điều khoản tương ứng. Khi không có nhóm, hai bản cuộn độc lập.">
            <input type="checkbox" checked={sync} onChange={(event) => setSync(event.target.checked)} />
            Đồng bộ cuộn
          </label>
          <ExportReport key={bundleKey} bundle={bundle} selected={selected} visible={visibleState?.key === bundleKey ? visibleState.indices : []} />
          {mode === 'diff' && <>
            <span className="rounded bg-label-deleted-bg px-1.5 py-0.5 text-label-deleted-fg line-through">Đã xóa</span>
            <span className="rounded bg-label-added-bg px-1.5 py-0.5 text-label-added-fg underline">Đã thêm</span>
          </>}
          {back && <button type="button" onClick={back} className="cursor-pointer rounded border border-border bg-card px-2 py-1 font-semibold text-primary">Quay lại ({current?.history.length})</button>}
          <button type="button" aria-expanded={!collapsed} aria-controls="document-detail"
            onClick={() => setCollapsed(!collapsed)} className="cursor-pointer rounded border border-border bg-card px-2 py-1 font-semibold text-primary">
            {collapsed ? 'Mở chi tiết' : 'Thu gọn chi tiết'}
          </button>
        </div>
      </BundleOverview>
      {mode === 'diff' && (!diff || diff.coarse || (!diff.old.length && !diff.new.length)) && (
        <p role="status" className="shrink-0 px-4 pb-1 text-xs text-muted-foreground 2xl:px-7">
          {!diff ? 'Chọn một thay đổi để so sánh câu chữ.' : diff.coarse ? 'Nhóm dài. Phần được tô nằm giữa hai đoạn trùng ở đầu và cuối.' : 'Không có khác biệt về từ ngữ hoặc dấu câu trong nhóm đang chọn.'}
        </p>
      )}
      {bundle.steps && (
        <div className="shrink-0 px-4 pb-2 2xl:px-7">
          <StepList steps={bundle.steps} />
        </div>
      )}
      <div
        ref={gridRef}
        style={columns}
        className="compare-grid mx-2 mb-3 grid min-h-0 flex-1 grid-cols-[18rem_1px_minmax(0,1fr)] overflow-hidden rounded-xl border border-border bg-card shadow-sm sm:mx-4 xl:grid-cols-[21rem_1px_minmax(0,1fr)] 2xl:mx-7"
      >
        <ChangeList
          key={bundleKey}
          changes={bundle.changes}
          trees={bundle}
          selected={selected}
          onSelect={(index) => go({ kind: 'change', index })}
          dashboard={dashboard}
          onClearDashboard={() => setDashboard(null)}
          onVisible={onVisible}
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
          style={{ gridTemplateRows: collapsed ? 'minmax(0,1fr)' : `minmax(0,${layout.rows}fr) 1px minmax(0,${100 - layout.rows}fr)` }}
          className="compare-workspace grid min-h-0 min-w-0"
        >
          <div
            ref={panesRef}
            style={{ gridTemplateColumns: `minmax(0,${layout.panes}fr) 1px minmax(0,${100 - layout.panes}fr)` }}
            className="compare-panes grid min-h-0 min-w-0"
          >
            <DocPane side="old" name={names?.old} title={SIDE_NAME.old} text={bundle.old.text} spans={spans.old} evidence={mode === 'evidence' ? evidence.old : NO_SPANS}
              diff={diff ? { spans: diff.old, kind: 'removed' } : undefined}
              target={visibleJump?.side === 'old' ? visibleJump.span : undefined}
              targetIsEvidence={visibleJump?.kind !== 'member'}
              suppressScroll={visibleJump?.side === 'new'} scrollKey={scrollKey} note={note('old')} />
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
            <DocPane side="new" name={names?.new} title={SIDE_NAME.new} text={bundle.new.text} spans={spans.new} evidence={mode === 'evidence' ? evidence.new : NO_SPANS}
              diff={diff ? { spans: diff.new, kind: 'added' } : undefined}
              target={visibleJump?.side === 'new' ? visibleJump.span : undefined}
              targetIsEvidence={visibleJump?.kind !== 'member'}
              suppressScroll={visibleJump?.side === 'old'} scrollKey={scrollKey} note={note('new')} />
          </div>
          {!collapsed && <Splitter
            orientation="horizontal"
            label="Chiều cao văn bản và chi tiết"
            value={layout.rows}
            min={ROWS_MIN}
            max={ROWS_MAX}
            onChange={(rows) => set({ rows })}
            onReset={() => set({ rows: DEFAULT_LAYOUT.rows })}
            container={detailRef}
          />}
          <div id="document-detail" hidden={collapsed} className={collapsed ? 'hidden' : 'grid min-h-0 grid-rows-[minmax(0,1fr)]'}>
          {target ? (
            <RefDetail
              target={target}
              trees={bundle}
              changes={bundle.changes}
              onSelect={(index) => go({ kind: 'change', index }, true)}
              onBack={back}
            />
          ) : (
            <ChangeDetail change={change} trees={bundle} onFollowRef={followRef} onBack={back}
              activeTab={tab} onTab={setTab}
              canJump={canJump} activeSpan={current?.jump}
              onCitation={(c) => jumpTo(c.side, [c.char_start, c.char_end], 'citation')}
              onMember={(side, id) => {
                const node = nodes[side].get(id)
                if (node) jumpTo(side, node.span, 'member')
              }} />
          )}
          </div>
        </div>
      </div>
    </>
  )
}
