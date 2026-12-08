import { createElement } from 'react'
import { renderToStaticMarkup } from 'react-dom/server'
import { describe, expect, it } from 'vitest'
import type { ChangeView } from '../types'
import { ChangeDetail } from './ChangeDetail'
import { ChangeList } from './ChangeList'
import { DocPane } from './DocPane'
import { UploadPanel } from './UploadPanel'
import { UploadFirstApp } from '../UploadFirstApp'

const change: ChangeView = {
  pair_id: 'p1@old/d2|p1@new/d2',
  old_ids: ['p1@old/d2'],
  new_ids: ['p1@new/d2'],
  labels: ['UNCHANGED'],
  indirect: true,
  via_refs: ['p1@old/d16'],
  explanation: 'Điều 2 dẫn chiếu Điều 16 đã sửa.',
  citations: [
    { side: 'old', node_id: 'p1@old/d2', quote: 'theo Điều 16', char_start: 4, char_end: 16 },
    { side: 'new', node_id: 'p1@new/d2', quote: 'không tìm thấy', char_start: -1, char_end: -1 },
  ],
  verify_notes: ['relocated citation old:d2'],
  error: 'LLM output failed the schema',
  method: 'c2+rule',
  spans: { old: [[4, 16]], new: [] },
}

describe('component markup (smoke)', () => {
  it('DocPane escapes the text and marks the spans', () => {
    const html = renderToStaticMarkup(
      createElement(DocPane, { title: 'Bản cũ', text: 'Áp <b> theo Điều 16 nhé', spans: [[7, 19]], scrollKey: 1, note: null }),
    )
    expect(html).toContain('Áp &lt;b&gt;')
    expect(html.match(/<mark/g)).toHaveLength(1)
    expect(html).toContain('>theo Điều 16</mark>')
  })

  it('ChangeDetail shows flags, error, refs, citations and notes', () => {
    const html = renderToStaticMarkup(createElement(ChangeDetail, { change }))
    for (const text of ['UNC', 'Không đổi', 'Gián tiếp', 'old:d16', 'Lỗi', 'LLM output failed the schema',
      'theo Điều 16', 'không định vị được', 'relocated citation old:d2', 'c2+rule']) {
      expect(html).toContain(text)
    }
    expect(html.match(/không định vị được/g)).toHaveLength(1)
  })

  it('ChangeList shows an UNCHANGED change that has an error', () => {
    const html = renderToStaticMarkup(createElement(ChangeList, { changes: [change], selected: null, onSelect: () => {} }))
    expect(html).toContain('Hiển thị 1 / 1 thay đổi')
    expect(html).toContain('d2 → d2')
    expect(html).toContain('border-l-error')
    expect(html).toContain('bg-error text-on-error')
    expect(html).toMatch(/<\/svg>Lỗi<\/span>/)
  })

  it('UploadPanel on the landing screen has a heading, two labelled inputs and no cancel button', () => {
    const html = renderToStaticMarkup(createElement(UploadPanel, { landing: true, onResult: () => {} }))
    expect(html).toContain('So sánh hai phiên bản văn bản quy định')
    expect(html.match(/type="file"/g)).toHaveLength(2)
    expect(html).toContain('>Bản cũ</label>')
    expect(html).toContain('>Bản mới</label>')
    expect(html).toContain('>Phân tích</button>')
    expect(html).not.toContain('Quay lại')
  })

  it('UploadPanel keeps the cancel button when there is something to go back to', () => {
    const html = renderToStaticMarkup(createElement(UploadPanel, { onResult: () => {}, onCancel: () => {} }))
    expect(html).toContain('Quay lại')
    expect(html).not.toContain('So sánh hai phiên bản')
  })

  it('the app opens on the upload panel, with no run picker or saved pairs', () => {
    const html = renderToStaticMarkup(createElement(UploadFirstApp))
    expect(html).toContain('So sánh hai phiên bản văn bản quy định')
    expect(html).not.toContain('Cấu hình')
    expect(html).not.toContain('Cặp văn bản')
    expect(html).not.toContain('Tải lên 2 văn bản')
    expect(html).not.toContain('Quay lại')
  })
})
