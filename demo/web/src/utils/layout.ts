// Sizes of the three resizable boundaries in the viewer, as percentages of their container.

export type Layout = {
  /** change list width, % of the viewer width; null keeps the responsive default (18rem, 21rem from xl) */
  list: number | null
  /** old pane width, % of the panes row */
  panes: number
  /** panes row height, % of the right area */
  rows: number
}

export const LAYOUT_KEY = 'vireg-demo-layout'

export const DEFAULT_LAYOUT: Layout = { list: null, panes: 50, rows: 60 }

export const LIST_MIN_REM = 14
export const LIST_MAX = 40
export const PANES_MIN = 25
export const PANES_MAX = 75
export const ROWS_MIN = 20
export const ROWS_MAX = 80

export type Orientation = 'vertical' | 'horizontal'

export function clamp(value: number, min: number, max: number): number {
  return Math.min(max, Math.max(min, value))
}

/** The 14rem list minimum as a % of the viewer width (never above the 40% maximum). */
export function listMinPercent(widthPx: number, remPx = 16): number {
  if (!(widthPx > 0)) return 0
  return Math.min(LIST_MAX, ((LIST_MIN_REM * remPx) / widthPx) * 100)
}

/** Where a pointer at pos falls inside [start, start + size], in %. */
export function pointerPercent(pos: number, start: number, size: number): number {
  return size > 0 ? ((pos - start) / size) * 100 : 0
}

/**
 * The new value for a key on a separator, or null when the key does nothing.
 * A vertical separator (between columns) moves with Left/Right, a horizontal one with Up/Down;
 * 2% a press, 10% with Shift; Home/End go to the limits.
 */
export function keyStep(key: string, shift: boolean, orientation: Orientation, value: number, min: number, max: number): number | null {
  const step = shift ? 10 : 2
  const [less, more] = orientation === 'vertical' ? ['ArrowLeft', 'ArrowRight'] : ['ArrowUp', 'ArrowDown']
  if (key === less) return clamp(value - step, min, max)
  if (key === more) return clamp(value + step, min, max)
  if (key === 'Home') return min
  if (key === 'End') return max
  return null
}

function num(value: unknown): number | null {
  return typeof value === 'number' && Number.isFinite(value) ? value : null
}

/** A stored layout, field by field: invalid fields fall back to the default, valid ones are clamped. */
export function parseLayout(raw: string | null): Layout {
  let data: unknown = null
  try {
    data = raw === null ? null : JSON.parse(raw)
  } catch {
    data = null
  }
  if (typeof data !== 'object' || data === null || Array.isArray(data)) return DEFAULT_LAYOUT
  const o = data as Record<string, unknown>
  const list = num(o.list)
  const panes = num(o.panes)
  const rows = num(o.rows)
  return {
    list: list === null ? null : clamp(list, 0, LIST_MAX),
    panes: panes === null ? DEFAULT_LAYOUT.panes : clamp(panes, PANES_MIN, PANES_MAX),
    rows: rows === null ? DEFAULT_LAYOUT.rows : clamp(rows, ROWS_MIN, ROWS_MAX),
  }
}

export function loadLayout(): Layout {
  try {
    return typeof localStorage === 'undefined' ? DEFAULT_LAYOUT : parseLayout(localStorage.getItem(LAYOUT_KEY))
  } catch {
    return DEFAULT_LAYOUT
  }
}

export function saveLayout(layout: Layout): void {
  try {
    if (typeof localStorage !== 'undefined') localStorage.setItem(LAYOUT_KEY, JSON.stringify(layout))
  } catch {
    // storage full or blocked: the layout just is not remembered
  }
}
