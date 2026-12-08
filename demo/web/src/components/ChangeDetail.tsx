import type { ReactNode } from 'react'
import { SIDE_NAME } from '../styles'
import type { ChangeView } from '../types'
import { shortId } from '../utils/changes'
import { cleanExplanation } from '../utils/explanation'
import { ErrorFlag, IndirectFlag, LabelChip, NoLabelChip } from './Badges'

function Field({ title, children }: { title: string; children: ReactNode }) {
  return (
    <div className="min-w-0">
      <h3 className="text-xs font-semibold tracking-wide text-muted-foreground uppercase">{title}</h3>
      <div className="mt-1 text-sm [overflow-wrap:anywhere]">{children}</div>
    </div>
  )
}

function ids(list: string[]): string {
  return list.length > 0 ? list.map((id) => shortId(id)).join(', ') : '—'
}

/** Everything known about the selected change. */
export function ChangeDetail({ change }: { change: ChangeView | null }) {
  if (change === null) {
    return (
      <section aria-label="Chi tiết thay đổi" className="flex min-h-0 items-center justify-center bg-background p-6">
        <p className="text-sm text-muted-foreground">Chọn một thay đổi trong danh sách bên trái để xem chi tiết.</p>
      </section>
    )
  }

  return (
    <section aria-label="Chi tiết thay đổi" className="min-h-0 overflow-y-auto bg-background p-6">
      <div className="flex flex-wrap items-center gap-2">
        {change.labels.length === 0 ? (
          <NoLabelChip />
        ) : (
          change.labels.map((l) => <LabelChip key={l} label={l} />)
        )}
        {change.indirect && <IndirectFlag viaRefs={change.via_refs} />}
        {change.error !== null && <ErrorFlag />}
      </div>

      {change.error !== null && (
        <p className="mt-3 rounded border border-l-4 border-error-soft border-l-error bg-error-soft p-3 text-sm text-foreground [overflow-wrap:anywhere]">
          <span className="font-semibold text-error">Lỗi: </span>
          {change.error}
        </p>
      )}

      <div className="mt-4 grid gap-x-6 gap-y-4 xl:grid-cols-2">
        <div className="min-w-0 space-y-4">
          <Field title="Giải thích">
            {change.explanation ? <p className="leading-relaxed">{cleanExplanation(change.explanation)}</p> : <p className="text-muted-foreground">(không có)</p>}
          </Field>
          <Field title="Điều khoản">
            <p className="font-mono text-xs">
              {SIDE_NAME.old}: {ids(change.old_ids)} · {SIDE_NAME.new}: {ids(change.new_ids)}
            </p>
          </Field>
          {change.via_refs.length > 0 && (
            <Field title="Tham chiếu (via_refs)">
              <p className="font-mono text-xs">{change.via_refs.map((r) => shortId(r, true)).join(', ')}</p>
            </Field>
          )}
          <Field title="Phương pháp">
            <p className="font-mono text-xs">{change.method}</p>
          </Field>
        </div>

        <div className="min-w-0 space-y-4">
          <Field title={`Trích dẫn (${change.citations.length})`}>
            {change.citations.length === 0 ? (
              <p className="text-muted-foreground">(không có)</p>
            ) : (
              <ul className="space-y-2">
                {change.citations.map((c, i) => (
                  <li key={i} className="rounded border border-border bg-card p-3">
                    <p className="flex flex-wrap items-center gap-x-2 text-xs text-muted-foreground">
                      <span className="font-semibold text-foreground">{SIDE_NAME[c.side]}</span>
                      <span className="font-mono">{shortId(c.node_id)}</span>
                      {c.char_start < 0 && <span className="italic">không định vị được</span>}
                    </p>
                    <blockquote className="mt-1 border-l-2 border-border pl-3 leading-relaxed">“{c.quote}”</blockquote>
                  </li>
                ))}
              </ul>
            )}
          </Field>
          {change.verify_notes.length > 0 && (
            <Field title="Ghi chú kiểm chứng">
              <ul className="list-disc space-y-1 pl-5">
                {change.verify_notes.map((n, i) => (
                  <li key={i}>{n}</li>
                ))}
              </ul>
            </Field>
          )}
        </div>
      </div>
    </section>
  )
}
