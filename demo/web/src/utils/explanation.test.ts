import { describe, expect, it } from 'vitest'
import { cleanExplanation, humanizeIds } from './explanation'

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

describe('humanizeIds', () => {
  it.each([
    ['Điều d16 đã thay đổi', 'Điều 16 đã thay đổi'],
    ['Điều d18/k2 mà node d18/k1 dẫn chiếu', 'Khoản 2 Điều 18 mà Khoản 1 Điều 18 dẫn chiếu'],
    ['Khoản mới [d23/k2] để quy định', 'Khoản mới Khoản 2 Điều 23 để quy định'],
    ['[d6/k11] và [d7/k8]', 'Khoản 11 Điều 6 và Khoản 8 Điều 7'],
    ['(d20/k2 → d24/k5)', '(Khoản 2 Điều 20 → Khoản 5 Điều 24)'],
    ['(d16/k2_2 → d14/k3)', '(Khoản 2 Điều 16 → Khoản 3 Điều 14)'],
    ['Điều khoản d22/k1, d22/k2 và d22/k3', 'Khoản 1 Điều 22, Khoản 2 Điều 22 và Khoản 3 Điều 22'],
    ['từ [d4] chuyển sang [d3/k4]', 'từ Điều 4 chuyển sang Khoản 4 Điều 3'],
  ])('rewrites the real example %s', (input, expected) => {
    expect(humanizeIds(input)).toBe(expected)
  })

  it('turns an old:/new: prefix into a side note', () => {
    expect(humanizeIds('So old:d3/k1 với new:d3/k2')).toBe('So Khoản 1 Điều 3 (bản cũ) với Khoản 2 Điều 3 (bản mới)')
    expect(humanizeIds('[new:d5]')).toBe('Điều 5 (bản mới)')
  })

  it('handles the điểm level, including đ', () => {
    expect(humanizeIds('Điểm d3/k1/a và d3/k1/đ')).toBe('Điểm a Khoản 1 Điều 3 và Điểm đ Khoản 1 Điều 3')
  })

  it('drops the duplicate suffix of a khoản', () => {
    expect(humanizeIds('d9/k2_2')).toBe('Khoản 2 Điều 9')
  })

  it('keeps the letter suffix of an điều', () => {
    expect(humanizeIds('Điều d29a và d29a/k1')).toBe('Điều 29a và Khoản 1 Điều 29a')
  })

  it('does not touch lookalikes', () => {
    for (const s of ['đd3', 'ID3', 'dd3', 'D3', 'd29ab', 'd3/k1x', 'gold:d3', 'v2.d3.1', 'Lớp 10', 'a_d3'])
      expect(humanizeIds(s)).toBe(s)
  })

  it('returns text without ids unchanged', () => {
    const s = 'Thêm điều kiện (xem Điều 5), thời hạn 10 ngày.'
    expect(humanizeIds(s)).toBe(s)
    expect(humanizeIds('')).toBe('')
  })

  it('keeps a lone bracket', () => {
    expect(humanizeIds('[d3 xong')).toBe('[Điều 3 xong')
  })

  it('runs after marker removal inside cleanExplanation', () => {
    expect(cleanExplanation('Sửa [d23/k2] (L4 → SCOPE) và chuyển d16/k2_2 sang new:d14/k3.')).toBe(
      'Sửa Khoản 2 Điều 23 và chuyển Khoản 2 Điều 16 sang Khoản 3 Điều 14 (bản mới).',
    )
  })

  it('still humanizes when marker cleaning would leave nothing', () => {
    expect(cleanExplanation('(L4 → SCOPE)')).toBe('(L4 → SCOPE)')
  })
})
