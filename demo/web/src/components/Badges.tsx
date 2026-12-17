import { CHIP, FOCUS_RING, LABEL_STYLE } from '../styles'
import type { Label } from '../types'
import { shortId } from '../utils/changes'
import { sidedLabel, type Trees } from '../utils/refs'

const FLAG = 'inline-flex items-center gap-1 rounded px-2 text-xs font-semibold'

function IndirectIcon() {
  return (
    <svg aria-hidden="true" viewBox="0 0 16 16" className="size-3.5 shrink-0" fill="none" stroke="currentColor" strokeWidth="1.75" strokeLinecap="round" strokeLinejoin="round">
      <path d="M3 3v4.5a3 3 0 0 0 3 3h7" />
      <path d="m10 7.5 3 3-3 3" />
    </svg>
  )
}

function ErrorIcon() {
  return (
    <svg aria-hidden="true" viewBox="0 0 16 16" className="size-3.5 shrink-0" fill="none" stroke="currentColor" strokeWidth="1.75" strokeLinecap="round" strokeLinejoin="round">
      <path d="M8 2 1.5 13.5h13Z" />
      <path d="M8 6.5v3" />
      <path d="M8 11.75v.01" />
    </svg>
  )
}

/** A label chip with the technical identifier in its tooltip. */
export function LabelChip({ label, compact = false, nameOnly = false }: { label: Label; compact?: boolean; nameOnly?: boolean }) {
  const s = LABEL_STYLE[label]
  return (
    <span className={`${CHIP} ${s.chip}`} title={compact ? `${label}: ${s.name}` : label}>
      {!nameOnly && <span className="font-mono font-bold">{s.code}</span>}
      {(!compact || nameOnly) && <span>{s.name}</span>}
    </span>
  )
}

export function NoLabelChip() {
  return <span className={`${CHIP} border-error bg-error-soft text-error`}>Không có nhãn</span>
}

type IndirectProps = {
  viaRefs?: string[]
  /** the bundle's trees, to name the via_refs ("Điều 16 · bản cũ"); short ids without them */
  trees?: Trees
  onClick?: () => void
  ariaLabel?: string
}

/** A button when onClick is given (never inside another button, e.g. a ChangeList row). The short ids are the tooltip. */
export function IndirectFlag({ viaRefs = [], trees, onClick, ariaLabel }: IndirectProps) {
  const via = viaRefs.map((r) => sidedLabel(trees, r)).join(', ')
  const body = (
    <>
      <IndirectIcon />
      Gián tiếp
      {viaRefs.length > 0 && (
        <span title={viaRefs.map((r) => shortId(r, true)).join(', ')} className="font-normal [overflow-wrap:anywhere]">
          qua {via}
        </span>
      )}
    </>
  )
  if (onClick) {
    return (
      <button
        type="button"
        onClick={onClick}
        aria-label={ariaLabel}
        className={`${FLAG} py-1 cursor-pointer bg-indirect text-left text-on-indirect transition-opacity duration-150 hover:opacity-90 motion-reduce:transition-none ${FOCUS_RING}`}
      >
        {body}
      </button>
    )
  }
  return <span className={`${FLAG} py-0.5 bg-indirect text-on-indirect`}>{body}</span>
}

export function ErrorFlag() {
  return (
    <span className={`${FLAG} py-0.5 bg-error text-on-error`}>
      <ErrorIcon />
      Lỗi
    </span>
  )
}
