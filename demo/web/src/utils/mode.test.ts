import { describe, expect, it } from 'vitest'
import { appMode } from './mode'

describe('appMode', () => {
  it('opens on the upload screen by default', () => {
    expect(appMode('')).toBe('upload')
    expect(appMode('?')).toBe('upload')
    expect(appMode('?other=1')).toBe('upload')
  })

  it('opens the run browser for ?runs', () => {
    expect(appMode('?runs')).toBe('runs')
    expect(appMode('?runs=1')).toBe('runs')
    expect(appMode('?x=1&runs')).toBe('runs')
  })
})
