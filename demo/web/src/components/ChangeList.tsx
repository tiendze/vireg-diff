import { useEffect, useMemo, useRef, useState } from 'react'
import { CHIP, FOCUS_RING, LABEL_STYLE } from '../styles'
import { LABELS, type ChangeView, type Label } from '../types'
import { NO_LABEL, filterChanges, groupLabel, inDashboardGroup, labelCounts, nextVisible, primaryLabel, searchText, type DashboardFilter, type LabelKey } from '../utils/changes'
import { displaySpan, utf16Offsets } from '../utils/highlight'
import { cleanExplanation } from '../utils/explanation'
import { rowLabel, type Trees } from '../utils/refs'
import { ErrorFlag, IndirectFlag, LabelChip, NoLabelChip } from './Badges'

const ORDER: LabelKey[] = [...LABELS, NO_LABEL]

type Props = {
  changes: ChangeView[]
  /** the bundle's trees, for clause names; short ids without them */
  trees?: Trees
  selected: number | null
  onSelect: (index: number) => void
  dashboard?: DashboardFilter | null
  onClearDashboard?: () => void
  onVisible?: (indices: number[]) => void
}

/** Filterable list of changes. Filters reset when the parent remounts it for another bundle. */
export function ChangeList({ changes, trees, selected, onSelect, dashboard, onClearDashboard, onVisible }: Props) {
  const [picked, setPicked] = useState<ReadonlySet<LabelKey>>(new Set())
  const [hideUnchanged, setHideUnchanged] = useState(true)
  const [query, setQuery] = useState('')
  const [indirectOnly, setIndirectOnly] = useState(false)
  const [errorsOnly, setErrorsOnly] = useState(false)
  const [secondary, setSecondary] = useState<Label | ''>('')
  const [revealed, setRevealed] = useState<number | null>(null)
  const counts = useMemo(() => labelCounts(changes), [changes])
  const clauses = useMemo(() => changes.map((c) => rowLabel(trees, c)), [changes, trees])
  const secondaryLabels = useMemo(() => new Set(changes.flatMap((change) => change.labels.slice(1))), [changes])
  const searchable = useMemo(() => {
    const content = new Map<string, string>()
    if (trees) {
      for (const tree of [trees.old, trees.new]) {
        const offsets = utf16Offsets(tree.text)
        for (const node of tree.nodes) {
          const span = displaySpan(offsets, node.span)
          if (span) content.set(node.id, tree.text.slice(...span))
        }
      }
    }
    return changes.map((change, i) => {
      const ids = [...change.old_ids, ...change.new_ids]
      return searchText([clauses[i].text, clauses[i].title, change.pair_id, change.explanation,
        ...ids, ...ids.map((id) => content.get(id) ?? ''), ...change.citations.map((c) => c.quote)].join(' '))
    })
  }, [changes, clauses, trees])
  const filtered = useMemo(() => {
    const phrase = searchText(query)
    return filterChanges(changes, picked, hideUnchanged).filter(({ change, index }) =>
      (!indirectOnly || change.indirect) &&
      (!errorsOnly || change.error !== null) &&
      (!secondary || change.labels.slice(1).includes(secondary)) &&
      (!dashboard || inDashboardGroup(change, dashboard)) &&
      searchable[index].includes(phrase),
    )
  }, [changes, picked, hideUnchanged, indirectOnly, errorsOnly, secondary, query, searchable, dashboard])
  const hidden = selected !== null && !filtered.some((v) => v.index === selected)
  const visible = useMemo(() => hidden && revealed === selected && selected !== null
    ? [...filtered, { change: changes[selected], index: selected }].sort((a, b) => a.index - b.index)
    : filtered, [changes, filtered, hidden, revealed, selected])
  const indices = useMemo(() => visible.map(({ index }) => index), [visible])
  const previous = nextVisible(indices, selected, -1)
  const next = nextVisible(indices, selected, 1)
  const listRef = useRef<HTMLUListElement>(null)
  const directSelection = useRef<number | null>(null)
  useEffect(() => onVisible?.(indices), [indices, onVisible])

  // keep the selected row visible inside the list's own scroll container (also after a jump)
  useEffect(() => {
    if (selected === null) return
    const fromRow = directSelection.current === selected
    directSelection.current = null
    if (fromRow) return
    const frame = requestAnimationFrame(() => {
      const list = listRef.current
      const row = list?.querySelector(`[data-index="${selected}"]`)
      if (!list || !row) return
      const visible = list.getBoundingClientRect()
      const item = row.getBoundingClientRect()
      const adjust = item.top < visible.top ? item.top - visible.top : item.bottom > visible.bottom ? item.bottom - visible.bottom : 0
      if (adjust) list.scrollBy({ top: adjust, behavior: window.matchMedia('(prefers-reduced-motion: reduce)').matches ? 'auto' : 'smooth' })
    })
    return () => cancelAnimationFrame(frame)
  }, [selected, revealed])

  function reset() {
    setPicked(new Set())
    setHideUnchanged(false)
    setQuery('')
    setIndirectOnly(false)
    setErrorsOnly(false)
    setSecondary('')
    setRevealed(null)
    onClearDashboard?.()
  }

  function toggle(key: LabelKey) {
    const next = new Set(picked)
    if (next.has(key)) next.delete(key)
    else next.add(key)
    setPicked(next)
  }

  return (
    <aside aria-label="Danh sách thay đổi" className="flex max-h-80 min-h-0 min-w-0 flex-col bg-card lg:max-h-none">
      <div className="shrink-0 space-y-2 border-b border-border px-3 py-2.5">
        <h2 className="text-sm font-bold">Thay đổi điều khoản</h2>
        {dashboard && <button type="button" onClick={onClearDashboard} className={`text-xs text-primary underline ${FOCUS_RING}`}>Bỏ lọc từ tổng quan</button>}
        <input type="search" aria-label="Tìm thay đổi" placeholder="Tìm điều khoản, ID, nội dung…"
          value={query} onChange={(event) => setQuery(event.target.value)}
          className={`w-full rounded-md border border-border bg-background px-2.5 py-1.5 text-xs ${FOCUS_RING}`} />
        <details className="rounded-md border border-border px-2 py-1.5">
          <summary className="cursor-pointer text-xs font-semibold text-primary">
            Bộ lọc {(picked.size > 0 || indirectOnly || errorsOnly || secondary) ? '· Đang áp dụng' : ''}
          </summary>
          <p className="mt-2 mb-1 text-xs text-muted-foreground">Nhãn chính</p>
        <div className="flex flex-wrap gap-1">
          {ORDER.filter((key) => counts.has(key)).map((key) => {
            const on = picked.has(key)
            const look =
              key === NO_LABEL ? 'border-error bg-error-soft text-error' : LABEL_STYLE[key].chip
            return (
              <button
                key={key}
                type="button"
                aria-pressed={on}
                title={key === NO_LABEL ? 'Không có nhãn' : `${key}: ${LABEL_STYLE[key].name}`}
                onClick={() => toggle(key)}
                className={`${CHIP} ${look} cursor-pointer transition-shadow duration-150 motion-reduce:transition-none ${on ? 'ring-2 ring-foreground ring-offset-1' : 'opacity-90 hover:opacity-100'} ${FOCUS_RING}`}
              >
                <span>{key === NO_LABEL ? 'Không nhãn' : LABEL_STYLE[key].name}</span>
                <span className="font-normal">{counts.get(key)}</span>
              </button>
            )
          })}
        </div>
        <div className="mt-2 flex flex-wrap items-center gap-2 text-xs">
          <label className="flex cursor-pointer items-center gap-2">
            <input
              type="checkbox"
              className={`size-4 cursor-pointer accent-primary ${FOCUS_RING}`}
              checked={hideUnchanged}
              onChange={(e) => setHideUnchanged(e.target.checked)}
            />
            Ẩn mục không đổi
          </label>
          <label className="flex items-center gap-1"><input type="checkbox" checked={indirectOnly} onChange={(e) => setIndirectOnly(e.target.checked)} /> Chỉ gián tiếp</label>
          <label className="flex items-center gap-1"><input type="checkbox" checked={errorsOnly} onChange={(e) => setErrorsOnly(e.target.checked)} /> Chỉ có lỗi</label>
          <label className="flex items-center gap-1">
            Nhãn phụ
            <select className="min-w-0 rounded border border-border" value={secondary} onChange={(e) => setSecondary(e.target.value as Label | '')}>
              <option value="">Tất cả</option>
              {LABELS.filter((label) => secondaryLabels.has(label)).map((label) => (
                <option key={label} value={label} title={label}>{LABEL_STYLE[label].name}</option>
              ))}
            </select>
          </label>
          <button type="button" onClick={reset} className={`cursor-pointer rounded px-1 text-primary underline ${FOCUS_RING}`}>Xóa bộ lọc</button>
        </div>
        </details>
        <div className="flex flex-wrap items-center justify-between gap-1 text-xs">
          <p className="text-muted-foreground" aria-live="polite">
          Hiển thị {visible.length} / {changes.length} thay đổi
          </p>
          <div className="flex gap-1" aria-label="Điều hướng thay đổi">
            {([[previous, 'Trước', 'Thay đổi trước'], [next, 'Sau', 'Thay đổi sau']] as const).map(([index, label, title]) => (
              <button key={title} type="button" aria-label={title} disabled={index === undefined}
                onClick={() => { if (index !== undefined) onSelect(index) }}
                className={`cursor-pointer rounded border border-border px-2 py-0.5 font-semibold text-primary disabled:opacity-45 ${FOCUS_RING}`}>
                {label}
              </button>
            ))}
          </div>
        </div>
      </div>

      {hidden && revealed !== selected && (
        <div className="shrink-0 bg-primary-soft px-3 py-2 text-xs">
          Mục đang xem bị ẩn.{' '}
          <button type="button" onClick={() => setRevealed(selected)} className={`cursor-pointer font-semibold text-primary underline ${FOCUS_RING}`}>
            Hiện mục này
          </button>
        </div>
      )}
      {visible.length === 0 ? (
        <p className="p-4 text-sm text-muted-foreground">Không có thay đổi nào khớp bộ lọc.</p>
      ) : (
        <ul ref={listRef} className="min-h-0 flex-1 space-y-2 overflow-y-auto bg-background/65 p-2.5">
          {visible.map(({ change, index }) => {
            const active = index === selected
            const group = groupLabel(change)
            const key = primaryLabel(change)
            const edge = change.error !== null || key === NO_LABEL ? 'border-l-error' : LABEL_STYLE[key].edge
            const bg = active ? 'bg-primary-soft' : change.error !== null ? 'bg-error-soft' : 'bg-card hover:bg-muted'
            return (
              <li key={index} data-index={index}>
                <button
                  type="button"
                  aria-pressed={active}
                  onClick={() => {
                    if (index !== selected) directSelection.current = index
                    onSelect(index)
                  }}
                  className={`block w-full cursor-pointer rounded-lg border border-l-4 p-2.5 text-left transition-colors duration-150 motion-reduce:transition-none ${edge} ${bg} ${active ? 'border-primary' : 'border-border'} ${FOCUS_RING}`}
                >
                  <span className="flex flex-wrap items-center gap-1">
                    {change.labels.length === 0 ? (
                      <NoLabelChip />
                    ) : (
                      change.labels.map((l) => <LabelChip key={l} label={l} nameOnly />)
                    )}
                    {change.indirect && <IndirectFlag />}
                    {change.error !== null && <ErrorFlag />}
                    {group && <span className="rounded bg-muted px-1.5 py-0.5 text-xs font-medium" title={group}>{change.old_ids.length} → {change.new_ids.length}</span>}
                  </span>
                  <span title={clauses[index].title} className="mt-1.5 block text-xs font-semibold text-foreground [overflow-wrap:anywhere]">
                    {clauses[index].text}
                  </span>
                  {change.explanation && (
                    <span className="mt-1 line-clamp-2 text-xs leading-relaxed text-muted-foreground">{cleanExplanation(change.explanation)}</span>
                  )}
                </button>
              </li>
            )
          })}
        </ul>
      )}
    </aside>
  )
}
