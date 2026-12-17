import { useEffect, useRef, useState, type KeyboardEvent, type PointerEvent, type RefObject } from 'react'
import { FOCUS_RING } from '../styles'
import { clamp, keyStep, pointerPercent, type Orientation } from '../utils/layout'

type Props = {
  /** vertical: a line between two columns (col-resize); horizontal: between two rows */
  orientation: Orientation
  label: string
  /** size of the section before the line (left or top), in % of the container */
  value: number
  min: number
  max: number
  onChange: (value: number) => void
  /** double-click: back to the default */
  onReset: () => void
  /** the element whose box the percentages refer to */
  container: RefObject<HTMLElement | null>
}

/**
 * A 1px line in its own grid track. The 8px hit area sits on the line and extends right (or down), away from
 * the scrollbar of the section before it. Drag, arrow keys (Shift: bigger steps), Home/End, double-click to reset.
 */
export function Splitter({ orientation, label, value, min, max, onChange, onReset, container }: Props) {
  const vertical = orientation === 'vertical'
  const [dragging, setDragging] = useState(false)
  // body styles to restore when the drag ends; null when not dragging
  const saved = useRef<{ userSelect: string; cursor: string } | null>(null)
  // where the drag started inside the hit area: the line is its left (top) edge, so the line does not jump to the pointer
  const grab = useRef(0)

  function stop() {
    const prev = saved.current
    if (prev === null) return
    document.body.style.userSelect = prev.userSelect
    document.body.style.cursor = prev.cursor
    saved.current = null
    setDragging(false)
  }

  // never leave the body unselectable if the splitter goes away mid-drag
  useEffect(
    () => () => {
      const prev = saved.current
      if (prev === null) return
      document.body.style.userSelect = prev.userSelect
      document.body.style.cursor = prev.cursor
    },
    [],
  )

  function onPointerDown(e: PointerEvent<HTMLDivElement>) {
    if (e.button !== 0) return
    e.currentTarget.setPointerCapture(e.pointerId)
    const hit = e.currentTarget.getBoundingClientRect()
    grab.current = vertical ? e.clientX - hit.left : e.clientY - hit.top
    const body = document.body.style
    saved.current = { userSelect: body.userSelect, cursor: body.cursor }
    body.userSelect = 'none'
    body.cursor = vertical ? 'col-resize' : 'row-resize'
    setDragging(true)
  }

  function onPointerMove(e: PointerEvent<HTMLDivElement>) {
    const box = container.current
    if (saved.current === null || !box) return
    const r = box.getBoundingClientRect()
    const pct = vertical
      ? pointerPercent(e.clientX - grab.current, r.left, r.width)
      : pointerPercent(e.clientY - grab.current, r.top, r.height)
    onChange(clamp(pct, min, max))
  }

  function onKeyDown(e: KeyboardEvent<HTMLDivElement>) {
    const next = keyStep(e.key, e.shiftKey, orientation, value, min, max)
    if (next === null) return
    e.preventDefault()
    onChange(next)
  }

  return (
    <div
      className={`compare-splitter relative transition-colors duration-150 motion-reduce:transition-none ${dragging ? 'bg-primary' : 'bg-border hover:bg-primary has-[:focus-visible]:bg-primary'}`}
    >
      <div
        role="separator"
        aria-orientation={orientation}
        aria-label={label}
        aria-valuenow={Math.round(value)}
        aria-valuemin={Math.round(min)}
        aria-valuemax={Math.round(max)}
        tabIndex={0}
        onPointerDown={onPointerDown}
        onPointerMove={onPointerMove}
        onPointerUp={stop}
        onPointerCancel={stop}
        onLostPointerCapture={stop}
        onDoubleClick={onReset}
        onKeyDown={onKeyDown}
        className={`absolute z-10 touch-none ${vertical ? 'inset-y-0 left-0 w-2 cursor-col-resize' : 'inset-x-0 top-0 h-2 cursor-row-resize'} ${FOCUS_RING}`}
      />
    </div>
  )
}
