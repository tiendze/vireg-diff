import { describe, expect, it } from 'vitest'
import { itemIndex, itemLink } from './runLocation'
import { mapGroupPoint } from './alignedScroll'
import { csvCell } from './reportExport'

describe('demo workflow', () => {
  it('resolves the second occurrence of a repeated ID', () => {
    const rows = [{ pair_id: 'A | Điều 1' }, { pair_id: 'B' }, { pair_id: 'A | Điều 1' }]
    const url = itemLink(new URL('http://demo/?runs&config=full&docPair=p2'), rows, 2)
    expect(itemIndex(url.searchParams, rows)).toBe(2)
    expect(url.searchParams.get('occurrence')).toBe('2')
    expect(url.searchParams.get('config')).toBe('full')
  })

  it('maps progress through a split without scrolling into the gap between its members', () => {
    expect(mapGroupPoint(75, [[0, 100]], [[120, 170], [350, 400]])).toBe(375)
    expect(mapGroupPoint(375, [[120, 170], [350, 400]], [[0, 100]])).toBe(75)
    expect(mapGroupPoint(220, [[120, 170], [350, 400]], [[0, 100]])).toBeNull()
  })

  it('preserves Vietnamese, quotes and newlines in cells and neutralizes formulas', () => {
    expect(csvCell('Điều 1, “Đào tạo”\n"Khóa học"')).toBe('"Điều 1, “Đào tạo”\n""Khóa học"""')
    expect(csvCell('=1+1')).toBe('"\'=1+1"')
  })
})
