import { describe, expect, it } from 'vitest'
import { cleanExplanation } from './explanation'

// Representative parentheticals taken from runs/full explanations.
const SAMPLES = [
  '(L5 → SCOPE)',
  '(L4.6 → SCOPE)',
  '(L7.2 → MODIFIED_NUMBER, MODIFIED_CONDITION)',
  '(điểm trung bình học kỳ/thông thường → điểm trung bình chung học kỳ/thông thường; L4.6 → MODIFIED_OBLIGATION)',
  '(L1.1 → MODIFIED_CONDITION)',
  '(L1.b → MODIFIED_DEADLINE)',
  '(L1.e → MODIFIED_CONDITION)',
  '(L1.1 → SCOPE)',
  '(L10 → SCOPE, CONDITION, DEADLINE)',
  '(L10 → MODIFIED_CONDITION)',
  '(L4.2 → MODIFIED_CONDITION)',
  '(L2 → CONDITION)',
  '(thay đổi từ \'kỷ luật đối với sinh viên vi phạm các quy định về thi, kiểm tra\' thành \'vi phạm đối với sinh viên\' - L2 → SCOPE)',
  '(L10.2 → MODIFIED_CONDITION)',
  '(L4.6 → CONDITION và SCOPE)',
  '(L11 → OBLIGATION)',
  '(L5.6 → SCOPE và OBLIGATION)',
  '(L13 → L16/k6 → MOVED)',
  '(L29 → L20)',
  '(L4.6, L4.7 → MODIFIED_NUMBER)',
  '(L1 → SCOPE và L2 → CONDITION)',
]

describe('cleanExplanation', () => {
  it.each(SAMPLES)('removes every L-marker from %s', (sample) => {
    const out = cleanExplanation(`Câu trước ${sample}, câu sau.`)
    expect(out).not.toMatch(/L\d/)
    expect(out).toContain('Câu trước')
    expect(out).toContain('câu sau.')
  })

  it('cleans the full real sentence', () => {
    const input =
      'Thay đổi phạm vi điều chỉnh (L4 → SCOPE), thời gian tối đa hoàn thành chương trình (L3 → DEADLINE), và đối tượng áp dụng (L4 → SCOPE); thêm điều kiện cụ thể cho sinh viên học liên thông (L5 → CONDITION)'
    expect(cleanExplanation(input)).toBe(
      'Thay đổi phạm vi điều chỉnh, thời gian tối đa hoàn thành chương trình, và đối tượng áp dụng; thêm điều kiện cụ thể cho sinh viên học liên thông',
    )
  })

  it('keeps ordinary content and the arrow in a mixed parenthetical', () => {
    expect(
      cleanExplanation('Đổi (điểm trung bình học kỳ → điểm trung bình chung học kỳ; L4.6 → MODIFIED_OBLIGATION).'),
    ).toBe('Đổi (điểm trung bình học kỳ → điểm trung bình chung học kỳ).')
  })

  it('removes a multi-label marker', () => {
    expect(cleanExplanation('Sửa số liệu (L7.2 → MODIFIED_NUMBER, MODIFIED_CONDITION) và điều kiện.')).toBe(
      'Sửa số liệu và điều kiện.',
    )
  })

  it('handles dotted indexes with Vietnamese letters', () => {
    expect(cleanExplanation('Sửa nghĩa vụ (L1.a.đ → MODIFIED_OBLIGATION).')).toBe('Sửa nghĩa vụ.')
  })

  it('handles truncated output with no closing paren', () => {
    expect(cleanExplanation('Sửa số liệu (L10.1 → MODIFIED_NUMBER, L10.2 → MODIFIED')).toBe('Sửa số liệu')
  })

  it('accepts the ASCII arrow', () => {
    expect(cleanExplanation('Sửa (L4->SCOPE) ngay.')).toBe('Sửa ngay.')
  })

  it('removes a marker outside parentheses with its separator', () => {
    expect(cleanExplanation('Thay đổi L4 → SCOPE, thêm điều kiện.')).toBe('Thay đổi, thêm điều kiện.')
  })

  it('returns text without markers unchanged', () => {
    const s = 'Thêm điều kiện (xem Điều 5), thời hạn  10 ngày.'
    expect(cleanExplanation(s)).toBe(s)
    expect(cleanExplanation('')).toBe('')
  })

  it('does not treat "Lớp 10 → 12" as a marker', () => {
    const s = 'Chuyển từ Lớp 10 → 12 theo quy định.'
    expect(cleanExplanation(s)).toBe(s)
  })

  it('returns the original if cleaning would leave nothing', () => {
    expect(cleanExplanation('(L4 → SCOPE)')).toBe('(L4 → SCOPE)')
  })
})
