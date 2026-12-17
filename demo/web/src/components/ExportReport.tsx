import { useEffect, useState } from 'react'
import { createPortal } from 'react-dom'
import { FOCUS_RING, LABEL_STYLE, SIDE_NAME } from '../styles'
import type { Bundle } from '../types'
import { buildReport, EXPORT_SCOPE, reportCsv, type DemoReport, type ExportScope } from '../utils/reportExport'

function download(content: string, type: string, name: string) {
  const url = URL.createObjectURL(new Blob([content], { type }))
  const link = document.createElement('a')
  link.href = url
  link.download = name
  link.click()
  window.setTimeout(() => URL.revokeObjectURL(url), 1000)
}

function PrintReport({ report }: { report: DemoReport }) {
  return (
    <article className="print-report" lang="vi">
      <h1>ViReg-Diff — Báo cáo đối chiếu văn bản</h1>
      <p>{report.doc_pair} · {report.config} · {report.source} · {EXPORT_SCOPE[report.scope]} ({report.results.length} mục)</p>
      <p>{SIDE_NAME.old}: {report.documents.old.title ?? '—'} · {SIDE_NAME.new}: {report.documents.new.title ?? '—'}</p>
      {report.metadata_source && <p>Nguồn tên văn bản: {report.metadata_source}</p>}
      {report.location && <p>Nguồn kết quả: <a href={report.location}>{report.location}</a></p>}
      {report.results.map(({ change, index, excerpts, link }) => (
        <section key={index}>
          <h2>Mục {index + 1} · {link ? <a href={link}>{change.pair_id}</a> : change.pair_id}</h2>
          <p><strong>Nhãn:</strong> {change.labels.map((label) => `${LABEL_STYLE[label]?.name ?? label} (${label})`).join(', ') || '—'}</p>
          <p><strong>Giải thích:</strong> {change.explanation || '—'}</p>
          <p><strong>Phương pháp:</strong> {change.method} · <strong>Gián tiếp:</strong> {change.indirect ? 'Có' : 'Không'}</p>
          {change.via_refs.length > 0 && <p><strong>Dẫn chiếu:</strong> {change.via_refs.join(', ')}</p>}
          {change.error && <p><strong>Lỗi:</strong> {change.error}</p>}
          {(['old', 'new'] as const).map((side) => (
            <div key={side}>
              <h3>Đoạn nguồn · {SIDE_NAME[side]}</h3>
              {excerpts[side].length ? excerpts[side].map((item) => (
                <blockquote key={item.id}><p>{item.id}{item.span && ` [${item.span.join(', ')})`}</p><p>{item.text ?? 'Không có đoạn nguồn trong kết quả.'}</p></blockquote>
              )) : <p>—</p>}
            </div>
          ))}
          <h3>Trích dẫn ({change.citations.length})</h3>
          {change.citations.map((citation, i) => (
            <blockquote key={i}>
              <p>{SIDE_NAME[citation.side]} · {citation.node_id} · [{citation.char_start}, {citation.char_end})</p>
              <p>{citation.quote}</p>
            </blockquote>
          ))}
          {change.verify_notes.length > 0 && <><h3>Ghi chú kiểm chứng</h3><ul>{change.verify_notes.map((note, i) => <li key={i}>{note}</li>)}</ul></>}
        </section>
      ))}
    </article>
  )
}

export function ExportReport({ bundle, visible, selected }: { bundle: Bundle; visible: number[]; selected: number | null }) {
  const [scope, setScope] = useState<ExportScope>('all')
  const [print, setPrint] = useState<DemoReport | null>(null)
  const ids = scope === 'all' ? bundle.changes.map((_, i) => i) : scope === 'filtered' ? visible : selected === null ? [] : [selected]

  useEffect(() => {
    if (!print) return
    const close = () => setPrint(null)
    window.addEventListener('afterprint', close)
    const frame = window.requestAnimationFrame(() => window.print())
    return () => {
      window.cancelAnimationFrame(frame)
      window.removeEventListener('afterprint', close)
    }
  }, [print])

  function exportAs(format: 'pdf' | 'csv' | 'json') {
    if (!ids.length) return
    const report = buildReport(bundle, scope, ids, new URL(window.location.href))
    const filename = `vireg-${bundle.config}-${bundle.doc_pair}-${scope}`.replace(/[^a-z0-9_.-]+/gi, '-')
    if (format === 'pdf') setPrint(report)
    else if (format === 'csv') download(reportCsv(report), 'text/csv;charset=utf-8', `${filename}.csv`)
    else download(JSON.stringify(report, null, 2), 'application/json;charset=utf-8', `${filename}.json`)
  }

  return (
    <details className="relative z-20">
      <summary className={`cursor-pointer rounded border border-border bg-card px-2 py-1 font-semibold text-primary ${FOCUS_RING}`}>Xuất báo cáo</summary>
      <div className="absolute right-0 z-20 mt-1 w-52 max-w-[70vw] space-y-2 rounded-md border border-border bg-card p-3 shadow-lg max-sm:fixed max-sm:top-auto max-sm:right-3">
        <label className="block font-medium">
          Phạm vi xuất
          <select value={scope} onChange={(event) => setScope(event.target.value as ExportScope)} className="mt-1 block w-full rounded border border-border px-1.5 py-1">
            {Object.entries(EXPORT_SCOPE).map(([value, label]) => <option key={value} value={value}>{label}</option>)}
          </select>
        </label>
        <p aria-live="polite">{ids.length ? `${ids.length} mục` : 'Phạm vi này chưa có mục để xuất.'}</p>
        <div className="flex flex-wrap gap-1">
          {(['pdf', 'csv', 'json'] as const).map((format) => (
            <button key={format} type="button" disabled={!ids.length} onClick={() => exportAs(format)}
              className={`cursor-pointer rounded border border-border px-2 py-1 font-semibold text-primary hover:bg-muted disabled:opacity-40 ${FOCUS_RING}`}>
              {format === 'pdf' ? 'In / PDF' : format.toUpperCase()}
            </button>
          ))}
        </div>
      </div>
      {print && createPortal(<PrintReport report={print} />, document.body)}
    </details>
  )
}
