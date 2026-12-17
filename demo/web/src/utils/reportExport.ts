import type { Bundle, Side, TreeView } from '../types'
import { DOCUMENT_METADATA_SOURCE, documentNames } from './documentMetadata'
import { displaySpan, utf16Offsets } from './highlight'
import { itemLink } from './runLocation'
import { nodeIndex } from './refs'

export type ExportScope = 'all' | 'filtered' | 'selected'
export const EXPORT_SCOPE = {
  all: 'Toàn bộ kết quả',
  filtered: 'Kết quả đang lọc',
  selected: 'Mục đang chọn',
} as const

function sourceLookup(tree: TreeView) {
  const nodes = nodeIndex(tree)
  const offsets = utf16Offsets(tree.text)
  return (id: string) => {
    const node = nodes.get(id)
    const span = node && displaySpan(offsets, node.span)
    return { id, span: node?.span ?? null, text: span ? tree.text.slice(...span) : null }
  }
}

export function buildReport(bundle: Bundle, scope: ExportScope, indices: number[], location: URL) {
  const names = documentNames(bundle.doc_pair)
  const lookup = { old: sourceLookup(bundle.old), new: sourceLookup(bundle.new) }
  const side = (key: Side) => ({ title: names?.[key] ?? null, ...bundle[key] })
  return {
    config: bundle.config,
    doc_pair: bundle.doc_pair,
    source: bundle.source,
    scope,
    location: bundle.source !== 'upload' ? location.href : null,
    metadata_source: names ? DOCUMENT_METADATA_SOURCE : null,
    documents: { old: side('old'), new: side('new') },
    steps: bundle.steps ?? [],
    results: indices.map((index) => {
      const change = bundle.changes[index]
      return {
        index,
        link: bundle.source !== 'upload' ? itemLink(location, bundle.changes, index).href : null,
        change,
        excerpts: { old: change.old_ids.map(lookup.old), new: change.new_ids.map(lookup.new) },
      }
    }),
  }
}

export type DemoReport = ReturnType<typeof buildReport>

export function csvCell(value: string | number | boolean): string {
  const text = String(value)
  const safe = /^\s*[=+\-@＝＋－＠]/u.test(text) || /^[\t\r\n]/u.test(text) ? `'${text}` : text
  return `"${safe.replaceAll('"', '""')}"`
}

export function reportCsv(report: DemoReport): string {
  const header = ['Cấu hình', 'Cặp văn bản', 'Nguồn kết quả', 'Phạm vi', 'Văn bản cũ', 'Văn bản mới', 'Nguồn tên văn bản',
    'Chỉ số dòng (0-based)', 'ID cặp điều khoản', 'Liên kết', 'ID cũ', 'ID mới', 'Nhãn', 'Giải thích',
    'Gián tiếp', 'Dẫn chiếu', 'Trích dẫn', 'Ghi chú kiểm chứng', 'Phương pháp', 'Lỗi', 'Đoạn nguồn cũ', 'Đoạn nguồn mới']
  const rows = report.results.map(({ index, link, change: c, excerpts }) => [
    report.config, report.doc_pair, report.source, report.scope, report.documents.old.title ?? '',
    report.documents.new.title ?? '', report.metadata_source ?? '', index, c.pair_id, link ?? '',
    JSON.stringify(c.old_ids), JSON.stringify(c.new_ids), JSON.stringify(c.labels), c.explanation, c.indirect,
    JSON.stringify(c.via_refs), JSON.stringify(c.citations), JSON.stringify(c.verify_notes), c.method, c.error ?? '',
    JSON.stringify(excerpts.old), JSON.stringify(excerpts.new),
  ])
  return '\uFEFF' + [header, ...rows].map((row) => row.map(csvCell).join(',')).join('\r\n') + '\r\n'
}
