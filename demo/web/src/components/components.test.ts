import { createElement } from 'react'
import { renderToStaticMarkup } from 'react-dom/server'
import { describe, expect, it } from 'vitest'
import type { ChangeView, TreeView } from '../types'
import { ChangeDetail } from './ChangeDetail'
import { ChangeList } from './ChangeList'
import { DocPane } from './DocPane'
import { RefDetail } from './RefDetail'
import { Splitter } from './Splitter'
import { UploadPanel } from './UploadPanel'
import { UploadFirstApp } from '../UploadFirstApp'
import { Viewer } from './Viewer'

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
  it('shows saved-result totals derived from the bundle', () => {
    const tree = { text: '', nodes: [] }
    const html = renderToStaticMarkup(createElement(Viewer, {
      bundleKey: 'saved', bundle: {
        config: 'demo', doc_pair: 'p1', source: 'verified', old: tree, new: tree,
        changes: [change, { ...change, labels: ['ADDED'], error: null }, { ...change, indirect: false, error: null }],
      },
    }))
    expect(html).toContain('aria-label="Tổng quan kết quả"')
    expect(html).toMatch(/Tổng thay đổi<\/dt><dd[^>]*>2<\/dd>/)
    expect(html).toMatch(/Thêm mới<\/dt><dd[^>]*>1<\/dd>/)
    expect(html).toMatch(/Ảnh hưởng gián tiếp<\/dt><dd[^>]*>2<\/dd>/)
  })

  it('exposes four detail tabs with one selected panel', () => {
    const html = renderToStaticMarkup(createElement(ChangeDetail, { change }))
    expect(html.match(/role="tab"/g)).toHaveLength(4)
    expect(html.match(/aria-selected="true"/g)).toHaveLength(1)
    expect(html.match(/ hidden=""/g)).toHaveLength(3)
  })

  it('distinguishes citation status and counts only recorded references', () => {
    const wrong = { ...change.citations[0], quote: 'một câu khác' }
    const html = renderToStaticMarkup(createElement(ChangeDetail, {
      change: { ...change, citations: [...change.citations, wrong] },
      canJump: (citation) => citation === change.citations[0],
      onCitation: () => {},
    }))
    for (const status of ['Khớp nguyên văn', 'Chưa định vị', 'Không khớp nguồn']) expect(html).toContain(status)
    expect(html).toMatch(/Trích dẫn<span[^>]*>3<\/span>/)
    expect(html).toMatch(/Dẫn chiếu<span[^>]*>1<\/span>/)
    expect(html).toContain('Đồ thị ảnh hưởng gián tiếp')
    expect(html.match(/Đi đến nguồn/g)).toHaveLength(1)
  })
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
      'theo Điều 16', 'không định vị được', 'Đã định vị lại trích dẫn ở bản cũ (d2)', 'c2+rule']) {
      expect(html).toContain(text)
    }
    expect(html.match(/không định vị được/g)).toHaveLength(1)
  })

  it('ChangeDetail splits verify notes into a list and a closed technical details block, dropping none', () => {
    const notes = [
      'relocated citation new:d3/k1',
      'dropped citation old:d4: outside pair',
      'resolver: steps=2, actions=get_change,finish',
      'resolver: forced finish',
      'unsupported',
    ]
    const html = renderToStaticMarkup(createElement(ChangeDetail, { change: { ...change, verify_notes: notes } }))
    for (const text of ['Đã định vị lại trích dẫn ở bản mới (d3/k1)', 'Đã bỏ trích dẫn ở bản cũ (d4): nằm ngoài cặp điều khoản',
      'Bộ giải tham chiếu: 2 bước (get_change, finish)', 'Bộ giải tham chiếu: dừng ở bước cuối (buộc kết thúc)', 'Không còn trích dẫn hợp lệ cho nhãn này']) {
      expect(html.split(text)).toHaveLength(2)
    }
    expect(html).toMatch(/<details[^>]*><summary[^>]*>Chi tiết kỹ thuật \(2\)<\/summary>/)
    expect(html).not.toMatch(/<details[^>]*open/)
    expect(html.indexOf('Đã bỏ trích dẫn')).toBeLessThan(html.indexOf('<details'))
  })

  it('ChangeDetail shows only the details block when every note is technical', () => {
    const html = renderToStaticMarkup(
      createElement(ChangeDetail, { change: { ...change, verify_notes: ['resolver: forced finish'] } }),
    )
    expect(html).not.toContain('Ghi chú kiểm chứng')
    expect(html).toContain('<details class="text-sm"><summary')
    expect(html).toContain('Bộ giải tham chiếu: dừng ở bước cuối (buộc kết thúc)')
    expect(html).not.toContain('list-disc space-y-1 pl-5">')
  })

  it('ChangeDetail turns via_refs and the indirect flag into labelled buttons when it can follow them', () => {
    const tree = (side: 'old' | 'new'): TreeView => ({
      text: '',
      nodes: [{ id: `p1@${side}/d16`, level: 'dieu', number: '16', title: '', span: [0, 0] }],
    })
    const html = renderToStaticMarkup(
      createElement(ChangeDetail, { change, trees: { old: tree('old'), new: tree('new') }, onFollowRef: () => {}, onBack: () => {} }),
    )
    expect(html).toContain('Điều 16 · bản cũ')
    expect(html).toContain('aria-label="Gián tiếp qua Điều 16 · bản cũ; đi tới điều khoản được dẫn chiếu"')
    expect(html).toContain('title="old:d16"')
    // d2 is not in these trees: the short id stands in
    expect(html).toContain('Bản cũ: <span title="d2">d2</span>')
    expect(html).toContain('Quay lại thay đổi trước')
    const actionButtons = html.match(/<button[^>]*>/g)?.filter((tag) => !tag.includes('role="tab"'))
    expect(actionButtons).toHaveLength(3)
  })

  it('RefDetail shows the referenced clause, its text and the related changes', () => {
    const trees = {
      old: { text: 'Điều 6. Abc\n1. Khoản một.', nodes: [{ id: 'p1@old/d6', level: 'dieu', number: '6', title: 'Abc', span: [0, 25] }] },
      new: { text: '', nodes: [] },
    } as { old: TreeView; new: TreeView }
    const related: ChangeView = { ...change, old_ids: ['p1@old/d6/k1'], new_ids: ['p1@new/d6/k1'], labels: ['REWORDED'] }
    const html = renderToStaticMarkup(
      createElement(RefDetail, {
        target: { kind: 'node', id: 'p1@old/d6', side: 'old', node: trees.old.nodes[0], related: [0] },
        trees,
        changes: [related],
        onSelect: () => {},
      }),
    )
    expect(html).toContain('Điều khoản được dẫn chiếu: Điều 6 · bản cũ')
    expect(html).toContain('1. Khoản một.')
    expect(html).toContain('RWD')
    // d6/k1 is not in the trees: the short id, once, since both sides read the same
    expect(html).toContain('title="d6/k1 → d6/k1"')
    expect(html).toContain('>d6/k1</span>')
    expect(html).not.toContain('Quay lại')
  })

  it('ChangeList shows an UNCHANGED change that has an error', () => {
    const html = renderToStaticMarkup(createElement(ChangeList, { changes: [change], selected: null, onSelect: () => {} }))
    expect(html).toContain('Hiển thị 1 / 1 thay đổi')
    expect(html).toMatch(/title="d2 → d2"[^>]*>d2<\/span>/)
    expect(html).toContain('border-l-error')
    expect(html).toContain('bg-error text-on-error')
    expect(html).toMatch(/<\/svg>Lỗi<\/span>/)
  })

  it('ChangeList and ChangeDetail name the clauses from the trees, keeping the short ids as tooltips', () => {
    const tree = (side: 'old' | 'new'): TreeView => ({
      text: '',
      nodes: [
        { id: `p1@${side}/d2`, level: 'dieu', number: '2', title: '', span: [0, 0] },
        { id: `p1@${side}/d2/k1`, level: 'khoan', number: '1', title: '', span: [0, 0] },
      ],
    })
    const trees = { old: tree('old'), new: tree('new') }
    const moved: ChangeView = { ...change, old_ids: ['p1@old/d2/k1'], new_ids: ['p1@new/d2/k1'], labels: ['MOVED'], error: null }
    const list = renderToStaticMarkup(createElement(ChangeList, { changes: [change, moved], trees, selected: null, onSelect: () => {} }))
    expect(list).toMatch(/title="d2 → d2"[^>]*>Điều 2<\/span>/)
    expect(list).toMatch(/title="d2\/k1 → d2\/k1"[^>]*>Khoản 1 Điều 2 → Khoản 1 Điều 2<\/span>/)
    const detail = renderToStaticMarkup(createElement(ChangeDetail, { change: moved, trees }))
    expect(detail).toContain('Bản cũ: <span title="d2/k1">Khoản 1 Điều 2</span> · Bản mới:')
    expect(detail).toContain('<span title="d2">Điều 2</span>')
  })

  it('Splitter is a focusable separator with its value and limits', () => {
    const html = renderToStaticMarkup(
      createElement(Splitter, {
        orientation: 'vertical',
        label: 'Độ rộng',
        value: 50.4,
        min: 25,
        max: 75,
        onChange: () => {},
        onReset: () => {},
        container: { current: null },
      }),
    )
    for (const text of ['role="separator"', 'aria-orientation="vertical"', 'aria-valuenow="50"', 'aria-valuemin="25"',
      'aria-valuemax="75"', 'tabindex="0"', 'cursor-col-resize', 'w-2']) {
      expect(html).toContain(text)
    }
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
