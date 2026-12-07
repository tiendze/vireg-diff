import { CHIP, LABEL_STYLE } from '../styles'
import type { Label } from '../types'
import { shortId } from '../utils/changes'

const FLAG = 'inline-flex items-center gap-1 rounded px-2 py-0.5 text-xs font-semibold'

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

/** A label chip: always the short code, plus the display name unless compact (then it is the tooltip). */
export function LabelChip({ label, compact = false }: { label: Label; compact?: boolean }) {
  const s = LABEL_STYLE[label]
  return (
    <span className={`${CHIP} ${s.chip}`} title={compact ? `${label}: ${s.name}` : label}>
      <span className="font-mono font-bold">{s.code}</span>
      {!compact && <span>{s.name}</span>}
    </span>
  )
}

export function NoLabelChip() {
  return <span className={`${CHIP} border-error bg-error-soft text-error`}>Không có nhãn</span>
}

export function IndirectFlag({ viaRefs = [] }: { viaRefs?: string[] }) {
  return (
    <span className={`${FLAG} bg-indirect text-on-indirect`}>
      <IndirectIcon />
      Gián tiếp
      {viaRefs.length > 0 && (
        <span className="font-mono font-normal [overflow-wrap:anywhere]">
          qua {viaRefs.map((r) => shortId(r, true)).join(', ')}
        </span>
      )}
    </span>
  )
}

export function ErrorFlag() {
  return (
    <span className={`${FLAG} bg-error text-on-error`}>
      <ErrorIcon />
      Lỗi
    </span>
  )
}
