import { describe, expect, it } from 'vitest'
import { describeNote } from './notes'

describe('describeNote', () => {
  it('describes relocated and repaired citations', () => {
    expect(describeNote('relocated citation new:d3/k1')).toEqual({
      text: 'Đã định vị lại trích dẫn ở bản mới (d3/k1)',
      technical: false,
    })
    expect(describeNote('relocated citation old:d3')).toEqual({ text: 'Đã định vị lại trích dẫn ở bản cũ (d3)', technical: false })
    expect(describeNote('repaired citation old:d3/k1')).toEqual({ text: 'Đã sửa lại trích dẫn ở bản cũ (d3/k1)', technical: false })
  })

  it('describes dropped citations with and without a reason', () => {
    expect(describeNote('dropped citation new:d3/k1: outside pair')).toEqual({
      text: 'Đã bỏ trích dẫn ở bản mới (d3/k1): nằm ngoài cặp điều khoản',
      technical: false,
    })
    expect(describeNote('dropped citation old:d3')).toEqual({ text: 'Đã bỏ trích dẫn ở bản cũ (d3)', technical: false })
    expect(describeNote('dropped citation old:d3/k2/pa: schema error: missing quote')).toEqual({
      text: 'Đã bỏ trích dẫn ở bản cũ (d3/k2/pa): schema error: missing quote',
      technical: false,
    })
  })

  it('marks resolver traces as technical and humanises them', () => {
    expect(describeNote('resolver: steps=4, actions=get_change,get_change,get_change,finish')).toEqual({
      text: 'Bộ giải tham chiếu: 4 bước (get_change, get_change, get_change, finish)',
      technical: true,
    })
    expect(describeNote('resolver: forced finish')).toEqual({
      text: 'Bộ giải tham chiếu: dừng ở bước cuối (buộc kết thúc)',
      technical: true,
    })
    expect(describeNote('resolver: something new')).toEqual({ text: 'Bộ giải tham chiếu: something new', technical: true })
  })

  it('keeps unknown notes as they are', () => {
    expect(describeNote('unsupported')).toEqual({ text: 'unsupported', technical: false })
    expect(describeNote('relocated citation old:d3: odd')).toEqual({ text: 'relocated citation old:d3: odd', technical: false })
    expect(describeNote('')).toEqual({ text: '', technical: false })
  })
})
