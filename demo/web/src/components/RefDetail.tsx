import { FOCUS_RING, SIDE_NAME } from '../styles'
import type { ChangeView } from '../types'
import { refLabel, rowLabel, type NodeTarget, type Trees } from '../utils/refs'
import { ErrorFlag, IndirectFlag, LabelChip, NoLabelChip } from './Badges'
import { BackButton, Field } from './ChangeDetail'
import { displaySpan, utf16Offsets } from '../utils/highlight'

type Props = {
  target: NodeTarget
  trees: Trees
  changes: ChangeView[]
  onSelect: (index: number) => void
  onBack?: () => void
}

/** A referenced clause that no change covers exactly: its text and the changes inside it. */
export function RefDetail({ target, trees, changes, onSelect, onBack }: Props) {
  const { node, side } = target
  const document = side ? trees[side].text : ''
  const span = node ? displaySpan(utf16Offsets(document), node.span) : null
  const text = span ? document.slice(...span) : null

  return (
    <section aria-label="Điều khoản được dẫn chiếu" className="min-h-0 overflow-y-auto bg-background p-6">
      {onBack && <BackButton onClick={onBack} />}
      <h2 tabIndex={-1} data-detail-heading className="text-base font-semibold outline-none [overflow-wrap:anywhere]">Điều khoản được dẫn chiếu: {refLabel(trees, target.id)}</h2>

      <div className="mt-4 grid gap-x-6 gap-y-4 xl:grid-cols-2">
        <Field title={side ? `Nội dung (${SIDE_NAME[side].toLowerCase()})` : 'Nội dung'}>
          {text === null ? (
            <p className="text-muted-foreground">Không tìm thấy điều khoản này trong văn bản.</p>
          ) : (
            <blockquote className="border-l-2 border-border pl-3 leading-relaxed whitespace-pre-wrap">{text}</blockquote>
          )}
        </Field>

        <Field title={`Thay đổi liên quan (${target.related.length})`}>
          {target.related.length === 0 ? (
            <p className="text-muted-foreground">(không có thay đổi nào trong điều khoản này)</p>
          ) : (
            <ul className="space-y-2">
              {target.related.map((index) => {
                const c = changes[index]
                const clauses = rowLabel(trees, c)
                return (
                  <li key={index}>
                    <button
                      type="button"
                      onClick={() => onSelect(index)}
                      className={`block w-full cursor-pointer rounded border border-border bg-card p-3 text-left transition-colors duration-150 hover:bg-muted motion-reduce:transition-none ${FOCUS_RING}`}
                    >
                      <span className="flex flex-wrap items-center gap-1">
                        {c.labels.length === 0 ? <NoLabelChip /> : c.labels.map((l) => <LabelChip key={l} label={l} compact />)}
                        {c.indirect && <IndirectFlag />}
                        {c.error !== null && <ErrorFlag />}
                      </span>
                      <span title={clauses.title} className="mt-1.5 block text-xs text-muted-foreground [overflow-wrap:anywhere]">
                        {clauses.text}
                      </span>
                    </button>
                  </li>
                )
              })}
            </ul>
          )}
        </Field>
      </div>
    </section>
  )
}
