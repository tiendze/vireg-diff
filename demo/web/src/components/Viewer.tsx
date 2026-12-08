import { useState } from 'react'
import { SIDE_NAME } from '../styles'
import type { Bundle } from '../types'
import { ChangeDetail } from './ChangeDetail'
import { ChangeList } from './ChangeList'
import { DocPane } from './DocPane'
import { StepList } from './UploadPanel'

const NO_SPANS: [number, number][] = []

export function Viewer({ bundle, bundleKey }: { bundle: Bundle; bundleKey: string }) {
  // clicks counts every selection, so clicking the same change again scrolls the panes back to it
  const [selection, setSelection] = useState<{ key: string; index: number; clicks: number } | null>(null)
  const selected = selection?.key === bundleKey ? selection.index : null
  const scrollKey = selected === null ? null : (selection?.clicks ?? null)
  const change = selected === null ? null : bundle.changes[selected]

  function note(side: 'old' | 'new'): string | null {
    if (!change || change.spans[side].length > 0) return null
    return `Thay đổi này không có đoạn tương ứng ở ${SIDE_NAME[side].toLowerCase()}.`
  }

  return (
    <>
      {bundle.steps && (
        <div className="shrink-0 border-b border-border bg-card px-6 py-2">
          <StepList steps={bundle.steps} />
        </div>
      )}
      <div className="grid min-h-0 flex-1 grid-cols-[18rem_minmax(0,1fr)] xl:grid-cols-[21rem_minmax(0,1fr)]">
        <ChangeList
          key={bundleKey}
          changes={bundle.changes}
          selected={selected}
          onSelect={(index) => setSelection({ key: bundleKey, index, clicks: (selection?.clicks ?? 0) + 1 })}
        />
        <div className="grid min-h-0 min-w-0 grid-rows-[minmax(0,3fr)_minmax(0,2fr)]">
          <div className="grid min-h-0 grid-cols-2 divide-x divide-border border-b border-border">
            <DocPane
              title={SIDE_NAME.old}
              text={bundle.old.text}
              spans={change?.spans.old ?? NO_SPANS}
              scrollKey={scrollKey}
              note={note('old')}
            />
            <DocPane
              title={SIDE_NAME.new}
              text={bundle.new.text}
              spans={change?.spans.new ?? NO_SPANS}
              scrollKey={scrollKey}
              note={note('new')}
            />
          </div>
          <ChangeDetail change={change} />
        </div>
      </div>
    </>
  )
}
