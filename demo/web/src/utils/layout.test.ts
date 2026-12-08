import { describe, expect, it } from 'vitest'
import { DEFAULT_LAYOUT, clamp, keyStep, listMinPercent, parseLayout, pointerPercent } from './layout'

describe('clamp and percentages', () => {
  it('clamps to the limits', () => {
    expect(clamp(10, 25, 75)).toBe(25)
    expect(clamp(90, 25, 75)).toBe(75)
    expect(clamp(40, 25, 75)).toBe(40)
  })

  it('turns 14rem into a % of the width, capped at the 40% maximum', () => {
    expect(listMinPercent(1120)).toBe(20)
    expect(listMinPercent(1120, 20)).toBe(25)
    expect(listMinPercent(400)).toBe(40)
    expect(listMinPercent(0)).toBe(0)
  })

  it('places a pointer inside its container', () => {
    expect(pointerPercent(300, 100, 800)).toBe(25)
    expect(pointerPercent(300, 100, 0)).toBe(0)
  })
})

describe('keyStep', () => {
  it('moves a vertical separator with Left/Right, 2% or 10% with Shift', () => {
    expect(keyStep('ArrowLeft', false, 'vertical', 50, 25, 75)).toBe(48)
    expect(keyStep('ArrowRight', true, 'vertical', 50, 25, 75)).toBe(60)
    expect(keyStep('ArrowUp', false, 'vertical', 50, 25, 75)).toBeNull()
  })

  it('moves a horizontal separator with Up/Down', () => {
    expect(keyStep('ArrowUp', false, 'horizontal', 60, 20, 80)).toBe(58)
    expect(keyStep('ArrowDown', true, 'horizontal', 60, 20, 80)).toBe(70)
    expect(keyStep('ArrowLeft', false, 'horizontal', 60, 20, 80)).toBeNull()
  })

  it('stops at the limits and jumps there with Home/End', () => {
    expect(keyStep('ArrowLeft', true, 'vertical', 30, 25, 75)).toBe(25)
    expect(keyStep('ArrowDown', true, 'horizontal', 75, 20, 80)).toBe(80)
    expect(keyStep('Home', false, 'vertical', 50, 25, 75)).toBe(25)
    expect(keyStep('End', false, 'horizontal', 50, 20, 80)).toBe(80)
    expect(keyStep('Enter', false, 'vertical', 50, 25, 75)).toBeNull()
  })
})

describe('parseLayout', () => {
  it('reads a stored layout', () => {
    expect(parseLayout('{"list":30,"panes":40,"rows":70}')).toEqual({ list: 30, panes: 40, rows: 70 })
  })

  it('falls back to the defaults for missing or unreadable data', () => {
    for (const raw of [null, '', 'not json', '[]', 'null', '42', '"x"']) {
      expect(parseLayout(raw)).toEqual(DEFAULT_LAYOUT)
    }
  })

  it('ignores invalid fields and clamps the rest', () => {
    expect(parseLayout('{"list":"wide","panes":null,"rows":1e9}')).toEqual({ list: null, panes: 50, rows: 80 })
    expect(parseLayout('{"list":95,"panes":-3,"rows":5}')).toEqual({ list: 40, panes: 25, rows: 20 })
  })
})
