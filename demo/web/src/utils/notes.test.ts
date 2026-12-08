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

  it('translates unsupported, with or without a suffix', () => {
    expect(describeNote('unsupported')).toEqual({ text: 'Không còn trích dẫn hợp lệ cho nhãn này', technical: false })
    expect(describeNote('unsupported: no quote')).toEqual({ text: 'Không còn trích dẫn hợp lệ cho nhãn này: no quote', technical: false })
  })

  it('translates the resolver via_ref notes', () => {
    expect(describeNote('resolver: dropped via_ref p1@old/d3/k1')).toEqual({
      text: 'Bộ giải tham chiếu: bỏ dẫn chiếu không hợp lệ (d3/k1)',
      technical: true,
    })
    expect(describeNote('resolver: no valid via_refs')).toEqual({
      text: 'Bộ giải tham chiếu: không tìm được dẫn chiếu hợp lệ',
      technical: true,
    })
  })

  it('keeps unknown notes as they are', () => {
    expect(describeNote('relocated citation old:d3: odd')).toEqual({ text: 'relocated citation old:d3: odd', technical: false })
    expect(describeNote('')).toEqual({ text: '', technical: false })
  })
})
