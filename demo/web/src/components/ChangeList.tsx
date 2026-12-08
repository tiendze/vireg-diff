import { useEffect, useMemo, useRef, useState } from 'react'
import { CHIP, FOCUS_RING, LABEL_STYLE } from '../styles'
import { LABELS, type ChangeView } from '../types'
import { NO_LABEL, filterChanges, labelCounts, primaryLabel, type LabelKey } from '../utils/changes'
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
}

/** Filterable list of changes. Filters reset when the parent remounts it for another bundle. */
export function ChangeList({ changes, trees, selected, onSelect }: Props) {
  const [picked, setPicked] = useState<ReadonlySet<LabelKey>>(new Set())
  const [hideUnchanged, setHideUnchanged] = useState(true)
  const counts = useMemo(() => labelCounts(changes), [changes])
  const clauses = useMemo(() => changes.map((c) => rowLabel(trees, c)), [changes, trees])
  const visible = useMemo(() => filterChanges(changes, picked, hideUnchanged), [changes, picked, hideUnchanged])
  const listRef = useRef<HTMLUListElement>(null)
  const hidden = selected !== null && !visible.some((v) => v.index === selected)

  // keep the selected row visible inside the list's own scroll container (also after a jump)
  useEffect(() => {
    if (selected === null) return
    const reduce = window.matchMedia?.('(prefers-reduced-motion: reduce)').matches ?? false
    listRef.current?.querySelector(`[data-index="${selected}"]`)?.scrollIntoView({ block: 'nearest', behavior: reduce ? 'auto' : 'smooth' })
  }, [selected])

  function toggle(key: LabelKey) {
    const next = new Set(picked)
    if (next.has(key)) next.delete(key)
    else next.add(key)
    setPicked(next)
  }

  return (
    <aside aria-label="Danh sách thay đổi" className="flex min-h-0 min-w-0 flex-col bg-card">
      <div className="shrink-0 space-y-3 border-b border-border p-4">
        <h2 className="text-sm font-semibold">Lọc theo nhãn chính</h2>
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
                <span className="font-mono font-bold">{key === NO_LABEL ? 'Không nhãn' : LABEL_STYLE[key].code}</span>
                <span className="font-normal">{counts.get(key)}</span>
              </button>
            )
          })}
        </div>
        <div className="flex flex-wrap items-center justify-between gap-2 text-sm">
          <label className="flex cursor-pointer items-center gap-2">
            <input
              type="checkbox"
              className={`size-4 cursor-pointer accent-primary ${FOCUS_RING}`}
              checked={hideUnchanged}
              onChange={(e) => setHideUnchanged(e.target.checked)}
            />
            Ẩn thay đổi <span className="font-mono font-bold">UNC</span>
          </label>
          {picked.size > 0 && (
            <button
              type="button"
              onClick={() => setPicked(new Set())}
              className={`cursor-pointer rounded px-1 text-muted-foreground underline underline-offset-2 hover:text-foreground ${FOCUS_RING}`}
            >
              Bỏ lọc
            </button>
          )}
        </div>
        <p className="text-xs text-muted-foreground" aria-live="polite">
          Hiển thị {visible.length} / {changes.length} thay đổi
        </p>
      </div>

      {hidden && <p className="shrink-0 px-4 pt-2 text-xs text-muted-foreground">Thay đổi đang xem bị ẩn bởi bộ lọc</p>}
      {visible.length === 0 ? (
        <p className="p-4 text-sm text-muted-foreground">Không có thay đổi nào khớp bộ lọc.</p>
      ) : (
        <ul ref={listRef} className="min-h-0 flex-1 space-y-2 overflow-y-auto p-3">
          {visible.map(({ change, index }) => {
            const active = index === selected
            const key = primaryLabel(change)
            const edge = change.error !== null || key === NO_LABEL ? 'border-l-error' : LABEL_STYLE[key].edge
            const bg = active ? 'bg-muted' : change.error !== null ? 'bg-error-soft' : 'bg-card hover:bg-background'
            return (
              <li key={index} data-index={index}>
                <button
                  type="button"
                  aria-pressed={active}
                  onClick={() => onSelect(index)}
                  className={`block w-full cursor-pointer rounded border border-l-4 p-3 text-left transition-colors duration-150 motion-reduce:transition-none ${edge} ${bg} ${active ? 'border-primary' : 'border-border'} ${FOCUS_RING}`}
                >
                  <span className="flex flex-wrap items-center gap-1">
                    {change.labels.length === 0 ? (
                      <NoLabelChip />
                    ) : (
                      change.labels.map((l) => <LabelChip key={l} label={l} compact />)
                    )}
                    {change.indirect && <IndirectFlag />}
                    {change.error !== null && <ErrorFlag />}
                  </span>
                  <span title={clauses[index].title} className="mt-1.5 block text-xs text-muted-foreground [overflow-wrap:anywhere]">
                    {clauses[index].text}
                  </span>
                  {change.explanation && (
                    <span className="mt-1 line-clamp-2 block text-sm">{cleanExplanation(change.explanation)}</span>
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
