import type { ReactNode } from 'react'
import { FOCUS_RING, SIDE_NAME } from '../styles'
import type { ChangeView } from '../types'
import { shortId } from '../utils/changes'
import { cleanExplanation } from '../utils/explanation'
import { describeNote } from '../utils/notes'
import { clauseLabel, clauseList, shortIds, sidedLabel, type Trees } from '../utils/refs'
import { ErrorFlag, IndirectFlag, LabelChip, NoLabelChip } from './Badges'

export function Field({ title, children }: { title: string; children: ReactNode }) {
  return (
    <div className="min-w-0">
      <h3 className="text-xs font-semibold tracking-wide text-muted-foreground uppercase">{title}</h3>
      <div className="mt-1 text-sm [overflow-wrap:anywhere]">{children}</div>
    </div>
  )
}

export function BackButton({ onClick }: { onClick: () => void }) {
  return (
    <button
      type="button"
      onClick={onClick}
      data-detail-back
      className={`mb-3 inline-flex cursor-pointer items-center gap-1 rounded px-1 text-sm text-muted-foreground underline underline-offset-2 hover:text-foreground ${FOCUS_RING}`}
    >
      <svg aria-hidden="true" viewBox="0 0 16 16" className="size-3.5 shrink-0" fill="none" stroke="currentColor" strokeWidth="1.75" strokeLinecap="round" strokeLinejoin="round">
        <path d="M13 8H3" />
        <path d="m7 4-4 4 4 4" />
      </svg>
      Quay lại thay đổi trước
    </button>
  )
}

function Notes({ notes }: { notes: string[] }) {
  const views = notes.map(describeNote)
  const plain = views.filter((n) => !n.technical)
  const technical = views.filter((n) => n.technical)
  const details = technical.length > 0 && (
    <details className={plain.length > 0 ? 'mt-2' : 'text-sm'}>
      <summary className={`cursor-pointer rounded text-xs text-muted-foreground hover:text-foreground ${FOCUS_RING}`}>
        Chi tiết kỹ thuật ({technical.length})
      </summary>
      <ul className="mt-1 list-disc space-y-1 pl-5 text-xs text-muted-foreground">
        {technical.map((n, i) => (
          <li key={i}>{n.text}</li>
        ))}
      </ul>
    </details>
  )
  // only technical notes: just the closed details, no heading
  if (plain.length === 0) return details
  return (
    <Field title="Ghi chú kiểm chứng">
      <ul className="list-disc space-y-1 pl-5">
        {plain.map((n, i) => (
          <li key={i}>{n.text}</li>
        ))}
      </ul>
      {details}
    </Field>
  )
}

type Props = {
  change: ChangeView | null
  /** the bundle's trees, for naming referenced clauses; short ids without them */
  trees?: Trees
  /** makes the via_refs (and the "Gián tiếp" flag) buttons that jump to the referenced clause */
  onFollowRef?: (id: string) => void
  /** set when there is a change to go back to */
  onBack?: () => void
}

/** Everything known about the selected change. */
export function ChangeDetail({ change, trees, onFollowRef, onBack }: Props) {
  if (change === null) {
    return (
      <section aria-label="Chi tiết thay đổi" className="flex min-h-0 items-center justify-center bg-background p-6">
        <p className="text-sm text-muted-foreground">Chọn một thay đổi trong danh sách bên trái để xem chi tiết.</p>
      </section>
    )
  }

  const label = (id: string) => sidedLabel(trees, id)
  const firstRef = change.via_refs[0]
  const flagTarget = onFollowRef && firstRef !== undefined ? firstRef : null
  const via = change.via_refs.map(label).join(', ')

  return (
    <section aria-label="Chi tiết thay đổi" className="min-h-0 overflow-y-auto bg-background p-6">
      {onBack && <BackButton onClick={onBack} />}
      <h2 tabIndex={-1} data-detail-heading className="sr-only outline-none">
        Chi tiết thay đổi
      </h2>
      <div className="flex flex-wrap items-center gap-2">
        {change.labels.length === 0 ? (
          <NoLabelChip />
        ) : (
          change.labels.map((l) => <LabelChip key={l} label={l} />)
        )}
        {change.indirect && (
          <IndirectFlag
            viaRefs={change.via_refs}
            trees={trees}
            onClick={flagTarget === null ? undefined : () => onFollowRef?.(flagTarget)}
            ariaLabel={
              flagTarget === null
                ? undefined
                : change.via_refs.length === 1
                  ? `Gián tiếp qua ${via}; đi tới điều khoản được dẫn chiếu`
                  : `Gián tiếp qua ${via}; đi tới ${label(flagTarget)}`
            }
          />
        )}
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
            <p>
              {SIDE_NAME.old}: <span title={shortIds(change.old_ids)}>{clauseList(trees, change.old_ids) ?? '—'}</span> · {SIDE_NAME.new}:{' '}
              <span title={shortIds(change.new_ids)}>{clauseList(trees, change.new_ids) ?? '—'}</span>
            </p>
          </Field>
          {change.via_refs.length > 0 && (
            <Field title="Tham chiếu (via_refs)">
              <ul className="flex flex-wrap gap-2">
                {change.via_refs.map((r) => (
                  <li key={r}>
                    {onFollowRef ? (
                      <button
                        type="button"
                        title={`${shortId(r, true)}: xem điều khoản được dẫn chiếu`}
                        onClick={() => onFollowRef(r)}
                        className={`inline-flex cursor-pointer items-center gap-1 rounded border border-border bg-card px-2 py-1 text-xs font-semibold text-foreground transition-colors duration-150 hover:bg-muted motion-reduce:transition-none ${FOCUS_RING}`}
                      >
                        {label(r)}
                        <svg aria-hidden="true" viewBox="0 0 16 16" className="size-3.5 shrink-0" fill="none" stroke="currentColor" strokeWidth="1.75" strokeLinecap="round" strokeLinejoin="round">
                          <path d="M3 8h10" />
                          <path d="m9 4 4 4-4 4" />
                        </svg>
                      </button>
                    ) : (
                      <span className="text-xs">{label(r)}</span>
                    )}
                  </li>
                ))}
              </ul>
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
                      <span title={shortId(c.node_id)}>{clauseLabel(trees, c.node_id)}</span>
                      {c.char_start < 0 && <span className="italic">không định vị được</span>}
                    </p>
                    <blockquote className="mt-1 border-l-2 border-border pl-3 leading-relaxed">“{c.quote}”</blockquote>
                  </li>
                ))}
              </ul>
            )}
          </Field>
          {change.verify_notes.length > 0 && <Notes notes={change.verify_notes} />}
        </div>
      </div>
    </section>
  )
}
