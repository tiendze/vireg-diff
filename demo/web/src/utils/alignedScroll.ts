import { useCallback, useEffect, useRef, type RefObject } from 'react'
import type { Bundle, Side } from '../types'
import { displaySpan, utf16Offsets, type TextSpan } from './highlight'

type Band = [number, number]
const ALIGN = 0.32

function combined(bands: Band[]): Band[] {
  const merged: Band[] = []
  for (const [start, end] of [...bands].sort((a, b) => a[0] - b[0])) {
    const previous = merged.at(-1)
    if (previous && start <= previous[1]) previous[1] = Math.max(previous[1], end)
    else merged.push([start, end])
  }
  return merged
}

/** Transfer progress through the member regions, without counting intervening gaps. */
export function mapGroupPoint(point: number, from: Band[], to: Band[]): number | null {
  const source = combined(from)
  const destination = combined(to)
  const size = (bands: Band[]) => bands.reduce((sum, [start, end]) => sum + end - start, 0)
  const sourceSize = size(source)
  const destinationSize = size(destination)
  if (!sourceSize || !destinationSize) return null
  let before = 0
  for (const [start, end] of source) {
    if (start <= point && point <= end) {
      let remaining = (before + point - start) / sourceSize * destinationSize
      for (const [first, last] of destination) {
        if (remaining <= last - first) return first + remaining
        remaining -= last - first
      }
      return destination.at(-1)?.[1] ?? null
    }
    before += end - start
  }
  return null
}

/** Assign document offsets to the text nodes that currently render them. */
function geometry(pane: HTMLElement, text: HTMLElement) {
  const entries: { node: Text; start: number; end: number }[] = []
  const walker = document.createTreeWalker(text, NodeFilter.SHOW_TEXT)
  let position = 0
  for (let next = walker.nextNode(); next; next = walker.nextNode()) {
    const node = next as Text
    entries.push({ node, start: position, end: position + node.length })
    position += node.length
  }
  const top = pane.getBoundingClientRect().top - pane.scrollTop
  const range = document.createRange()
  function rect(at: number) {
    let low = 0
    let high = entries.length
    while (low < high) {
      const mid = (low + high) >>> 1
      if (entries[mid].end <= at) low = mid + 1
      else high = mid
    }
    const entry = entries[low]
    if (!entry) return null
    range.setStart(entry.node, at - entry.start)
    range.setEnd(entry.node, at - entry.start + 1)
    return range.getBoundingClientRect()
  }
  return ([start, end]: TextSpan): Band | null => {
    const first = rect(start)
    const last = rect(end - 1)
    if (!first || !last || !first.height || !last.height || last.bottom <= first.top) return null
    return [first.top - top, last.bottom - top]
  }
}

export function useAlignedScroll(root: RefObject<HTMLElement | null>, bundle: Bundle, enabled: boolean) {
  const leader = useRef<Side | null>(null)
  useEffect(() => {
    if (!enabled || !root.current) return
    const panes = {
      old: root.current.querySelector<HTMLElement>('[data-scroll-side="old"]'),
      new: root.current.querySelector<HTMLElement>('[data-scroll-side="new"]'),
    }
    const texts = {
      old: panes.old?.querySelector<HTMLElement>('[data-document-text]'),
      new: panes.new?.querySelector<HTMLElement>('[data-document-text]'),
    }
    const { old, new: next } = panes
    if (!old || !next || !texts.old || !texts.new) return
    const boxes = { old, new: next }
    const content = { old: texts.old, new: texts.new }
    const sides = ['old', 'new'] as const
    const spans = Object.fromEntries(sides.map((side) => {
      const offsets = utf16Offsets(bundle[side].text)
      return [side, new Map(bundle[side].nodes.map((node) => [node.id, displaySpan(offsets, node.span)]))]
    })) as Record<Side, Map<string, TextSpan | null>>
    const groups = bundle.changes.filter((change) => change.old_ids.length && change.new_ids.length)
    let cached: Record<Side, Map<string, Band>> | null = null
    const invalidate = () => { cached = null }
    const resize = new ResizeObserver(invalidate)
    const mutation = new MutationObserver(invalidate)
    for (const side of sides) {
      resize.observe(boxes[side])
      resize.observe(content[side])
      mutation.observe(content[side], { childList: true, subtree: true, characterData: true })
    }
    document.fonts?.addEventListener('loadingdone', invalidate)

    function read() {
      if (cached) return cached
      const result = { old: new Map<string, Band>(), new: new Map<string, Band>() }
      for (const side of sides) {
        const bounds = geometry(boxes[side], content[side])
        for (const [id, span] of spans[side]) {
          const band = span && bounds(span)
          if (band) result[side].set(id, band)
        }
      }
      cached = result
      return result
    }
    let frame = 0
    const disposers = sides.map((side) => {
      const from = boxes[side]
      const other = side === 'old' ? 'new' : 'old'
      const to = boxes[other]
      const claim = () => { leader.current = side }
      const keydown = (event: KeyboardEvent) => {
        if (['ArrowUp', 'ArrowDown', 'PageUp', 'PageDown', 'Home', 'End', ' '].includes(event.key)) claim()
      }
      const scroll = () => {
        if (leader.current !== side) return
        cancelAnimationFrame(frame)
        frame = requestAnimationFrame(() => {
          if (leader.current !== side) return
          const map = read()
          const point = from.scrollTop + from.clientHeight * ALIGN
          let smallest = Infinity
          let aligned: number | null = null
          for (const group of groups) {
            const source = group[side === 'old' ? 'old_ids' : 'new_ids'].map((id) => map[side].get(id))
            const target = group[other === 'old' ? 'old_ids' : 'new_ids'].map((id) => map[other].get(id))
            if (!source.every((band) => band !== undefined) || !target.every((band) => band !== undefined)) continue
            const size = source.reduce((sum, [start, end]) => sum + end - start, 0)
            if (size >= smallest) continue
            const mapped = mapGroupPoint(point, source, target)
            if (mapped !== null) { smallest = size; aligned = mapped }
          }
          if (aligned !== null) to.scrollTop = Math.max(0, aligned - to.clientHeight * ALIGN)
        })
      }
      from.addEventListener('wheel', claim, { passive: true })
      from.addEventListener('pointerdown', claim, { passive: true })
      from.addEventListener('touchstart', claim, { passive: true })
      from.addEventListener('keydown', keydown)
      from.addEventListener('scroll', scroll, { passive: true })
      return () => {
        from.removeEventListener('wheel', claim)
        from.removeEventListener('pointerdown', claim)
        from.removeEventListener('touchstart', claim)
        from.removeEventListener('keydown', keydown)
        from.removeEventListener('scroll', scroll)
      }
    })
    return () => {
      leader.current = null
      cancelAnimationFrame(frame)
      disposers.forEach((dispose) => dispose())
      resize.disconnect()
      mutation.disconnect()
      document.fonts?.removeEventListener('loadingdone', invalidate)
    }
  }, [root, bundle, enabled])
  return useCallback(() => { leader.current = null }, [])
}
