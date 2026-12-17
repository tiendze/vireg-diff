import { useId, useState, type KeyboardEvent, type ReactNode } from 'react'
import { FOCUS_RING, SIDE_NAME } from '../styles'
import type { ChangeView, CitationView, Side } from '../types'
import { groupLabel, shortId } from '../utils/changes'
import { cleanExplanation } from '../utils/explanation'
import { describeNote } from '../utils/notes'
import { clauseLabel, clauseList, findNode, shortIds, sidedLabel, type Trees } from '../utils/refs'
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

function Notes({ notes, technicalOnly = false }: { notes: string[]; technicalOnly?: boolean }) {
  const views = notes.map(describeNote)
  const plain = technicalOnly ? [] : views.filter((n) => !n.technical)
  const technical = technicalOnly ? views.filter((n) => n.technical) : []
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
  canJump?: (citation: CitationView) => boolean
  onCitation?: (citation: CitationView) => void
  onMember?: (side: Side, id: string) => void
  activeSpan?: { side: Side; span: [number, number]; kind: 'citation' | 'member' }
  activeTab?: number
  onTab?: (index: number) => void
}

const TABS = ['Giải thích', 'Trích dẫn', 'Dẫn chiếu', 'Kỹ thuật'] as const

function DetailTabs({ panels, counts, activeTab, onTab }: {
  panels: Record<(typeof TABS)[number], ReactNode>
  counts: [number, number]
  activeTab?: number
  onTab?: (index: number) => void
}) {
  const id = useId()
  const [fallback, setFallback] = useState(0)
  const active = activeTab ?? fallback
  const setActive = onTab ?? setFallback

  function navigate(event: KeyboardEvent<HTMLButtonElement>, index: number) {
    const last = TABS.length - 1
    let next: number
    switch (event.key) {
      case 'ArrowLeft': next = index === 0 ? last : index - 1; break
      case 'ArrowRight': next = index === last ? 0 : index + 1; break
      case 'Home': next = 0; break
      case 'End': next = last; break
      default: return
    }
    event.preventDefault()
    setActive(next)
    event.currentTarget.parentElement?.querySelectorAll('button')[next]?.focus()
  }

  return (
    <>
      <div role="tablist" aria-label="Chi tiết thay đổi" className="flex shrink-0 gap-1 overflow-x-auto border-b border-border px-4">
        {TABS.map((label, index) => (
          <button key={label} type="button" role="tab" id={`${id}-tab-${index}`}
            aria-controls={`${id}-panel-${index}`} aria-selected={active === index}
            tabIndex={active === index ? 0 : -1} onClick={() => setActive(index)}
            onKeyDown={(event) => navigate(event, index)}
            className={`shrink-0 cursor-pointer border-b-2 border-transparent px-2 py-2 text-xs font-semibold text-muted-foreground hover:bg-muted aria-selected:border-primary aria-selected:text-primary sm:px-3 ${FOCUS_RING}`}>
            {label}
            {(index === 1 || index === 2) && <span className="ml-1 rounded bg-muted px-1 tabular-nums">{counts[index - 1]}</span>}
          </button>
        ))}
      </div>
      {TABS.map((label, index) => (
        <div key={label} role="tabpanel" id={`${id}-panel-${index}`} aria-labelledby={`${id}-tab-${index}`}
          hidden={active !== index} tabIndex={0} className={`min-h-0 flex-1 overflow-y-auto px-5 py-3 ${FOCUS_RING}`}>
          <div className="space-y-3">{panels[label]}</div>
        </div>
      ))}
    </>
  )
}

function ReferenceGraph({ change, trees, onFollowRef, onMember }: Pick<Props, 'trees' | 'onFollowRef' | 'onMember'> & { change: ChangeView }) {
  const refs = [...new Set(change.via_refs)]
  if (!refs.length) return <p className="text-sm text-muted-foreground">Thay đổi này không có dẫn chiếu.</p>
  return (
    <Field title={change.indirect ? 'Đồ thị ảnh hưởng gián tiếp' : 'Điều khoản được dẫn chiếu'}>
      {change.indirect && (
        <div className="mb-1 rounded-lg border border-border bg-primary-soft p-3">
          <p className="mb-1 text-xs font-semibold text-primary">Nhóm điều khoản chịu ảnh hưởng</p>
          <ul className="flex flex-wrap gap-1.5">
            {(['old', 'new'] as const).flatMap((side) => (side === 'old' ? change.old_ids : change.new_ids).map((id) => (
              <li key={`${side}:${id}`}>
                {onMember && trees && findNode(trees, id) ? (
                  <button type="button" onClick={() => onMember(side, id)} title={id}
                    className={`cursor-pointer rounded border border-border bg-card px-2 py-1 text-xs font-semibold hover:bg-muted ${FOCUS_RING}`}>
                    {sidedLabel(trees, id)}
                  </button>
                ) : <span className="text-xs">{sidedLabel(trees, id)}</span>}
              </li>
            )))}
          </ul>
        </div>
      )}
      <ul aria-label="Các nguồn dẫn chiếu" className={change.indirect ? 'ml-3 space-y-1.5 border-l border-border py-1' : 'space-y-1.5'}>
        {refs.map((id) => (
          <li key={id} className="flex items-center">
            {change.indirect && <span aria-hidden="true" className="w-4 shrink-0 border-t border-border" />}
            {onFollowRef ? (
              <button type="button" title={shortId(id, true)} onClick={() => onFollowRef(id)}
                className={`cursor-pointer rounded border border-border bg-card px-2 py-1 text-xs font-semibold text-primary hover:bg-muted ${FOCUS_RING}`}>
                {sidedLabel(trees, id)}
              </button>
            ) : <span className="text-xs">{sidedLabel(trees, id)}</span>}
          </li>
        ))}
      </ul>
    </Field>
  )
}

/** Everything known about the selected change. */
export function ChangeDetail({ change, trees, onFollowRef, onBack, canJump, onCitation, onMember, activeSpan, activeTab, onTab }: Props) {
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
  const group = groupLabel(change)

  return (
    <section aria-label="Chi tiết thay đổi" className="flex min-h-0 flex-col overflow-hidden bg-card">
      <div className="max-h-[40%] shrink-0 overflow-y-auto bg-card px-5 pt-3 pb-2">
        {onBack && <BackButton onClick={onBack} />}
        <h2 tabIndex={-1} data-detail-heading className="sr-only outline-none">
          Chi tiết thay đổi
        </h2>
        <div className="flex flex-wrap items-center gap-2">
          {change.labels.length === 0 ? <NoLabelChip /> : change.labels.map((l) => <LabelChip key={l} label={l} />)}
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
      </div>
      <DetailTabs activeTab={activeTab} onTab={onTab} counts={[change.citations.length, new Set(change.via_refs).size]} panels={{
        'Giải thích': <>
          {change.error !== null && (
            <p className="rounded border border-l-4 border-error-soft border-l-error bg-error-soft p-3 text-sm text-foreground [overflow-wrap:anywhere]">
              <span className="font-semibold text-error">Lỗi: </span>
              {change.error}
            </p>
          )}
          <Field title="Giải thích">
            {change.explanation ? <p className="leading-relaxed">{cleanExplanation(change.explanation)}</p> : <p className="text-muted-foreground">(không có)</p>}
          </Field>
          <Field title="Điều khoản">
            <p>
              {SIDE_NAME.old}: <span title={shortIds(change.old_ids)}>{clauseList(trees, change.old_ids) ?? '—'}</span> · {SIDE_NAME.new}:{' '}
              <span title={shortIds(change.new_ids)}>{clauseList(trees, change.new_ids) ?? '—'}</span>
            </p>
          </Field>
          {group && <Field title={`${group} · ${change.old_ids.length} → ${change.new_ids.length}`}>
            <div className="grid gap-2 sm:grid-cols-2">
              {(['old', 'new'] as const).map((side) => (
                <div key={side}>
                  <p className="mb-1 text-xs font-semibold">{SIDE_NAME[side]}</p>
                  <ul className="flex flex-wrap gap-1">
                    {(side === 'old' ? change.old_ids : change.new_ids).map((member) => (
                      <li key={member}>
                        <button type="button" title={member} onClick={() => onMember?.(side, member)}
                          disabled={!onMember || !trees?.[side].nodes.some((node) => node.id === member)}
                          className={`cursor-pointer rounded border border-border px-2 py-1 text-xs text-primary hover:bg-primary-soft disabled:cursor-default ${FOCUS_RING}`}>
                          {clauseLabel(trees, member)}
                        </button>
                      </li>
                    ))}
                  </ul>
                </div>
              ))}
            </div>
          </Field>}
        </>,
        'Trích dẫn': <>
          <Field title={`Trích dẫn (${change.citations.length})`}>
          <p className="mb-2 text-xs text-muted-foreground">Trạng thái đối chiếu câu trích với văn bản nguồn. Độ chính xác của lời giải thích cần được đánh giá riêng.</p>
          {change.citations.length === 0 ? (
            <p className="text-muted-foreground">(không có)</p>
          ) : (
            <ul className="space-y-2">
              {change.citations.map((c, i) => {
                const matched = canJump?.(c)
                const jumpable = !!onCitation && matched
                const active = activeSpan?.kind === 'citation' && activeSpan.side === c.side && activeSpan.span[0] === c.char_start && activeSpan.span[1] === c.char_end
                return (
                <li key={i} className="rounded-lg border border-border bg-background p-3">
                  <p className="flex flex-wrap items-center gap-x-2 text-xs text-muted-foreground">
                    <span className="font-semibold text-foreground">{SIDE_NAME[c.side]}</span>
                    <span title={shortId(c.node_id)}>{clauseLabel(trees, c.node_id)}</span>
                    {c.char_start < 0 ? <span className="rounded bg-muted px-1.5 py-0.5" title="Chưa định vị">không định vị được</span> :
                      matched === true ? <span className="rounded bg-label-added-bg px-1.5 py-0.5 text-label-added-fg">Khớp nguyên văn</span> :
                      matched === false ? <span className="rounded bg-error-soft px-1.5 py-0.5 text-error">Không khớp nguồn</span> : null}
                  </p>
                  {jumpable ? (
                    <button type="button" aria-pressed={active} onClick={() => onCitation(c)}
                      className={`mt-1 block w-full cursor-pointer rounded border-l-2 border-mark-edge pl-3 text-left leading-relaxed hover:bg-mark aria-pressed:bg-mark ${FOCUS_RING}`}>
                      <span className="block text-xs font-semibold text-primary">Đi đến nguồn</span>
                      “{c.quote}”
                    </button>
                  ) : <blockquote className="mt-1 border-l-2 border-border pl-3 leading-relaxed">“{c.quote}”</blockquote>}
                </li>
                )
              })}
            </ul>
          )}
          </Field>
          <Notes notes={change.verify_notes} />
        </>,
        'Dẫn chiếu': <ReferenceGraph change={change} trees={trees} onFollowRef={onFollowRef} onMember={onMember} />,
        'Kỹ thuật': <>
          <Field title="Phương pháp">
            <p className="font-mono text-xs">{change.method}</p>
          </Field>
          <Field title="ID cặp">
            <p className="font-mono text-xs">{change.pair_id}</p>
          </Field>
          <Notes notes={change.verify_notes} technicalOnly />
        </>,
      }} />
    </section>
  )
}
