import { FOCUS_RING } from '../styles'
import type { RunInfo } from '../types'

const SELECT = `h-9 cursor-pointer rounded border border-border bg-card px-2 text-sm ${FOCUS_RING}`

type Props = {
  runs: RunInfo[]
  config: string
  docPair: string
  onSelect: (config: string, docPair: string) => void
}

/** Config and doc pair pickers for the finished runs under runs/. */
export function RunPicker({ runs, config, docPair, onSelect }: Props) {
  const pairs = runs.find((r) => r.config === config)?.doc_pairs ?? []

  function pickConfig(next: string) {
    const nextPairs = runs.find((r) => r.config === next)?.doc_pairs ?? []
    onSelect(next, nextPairs.includes(docPair) ? docPair : (nextPairs[0] ?? ''))
  }

  return (
    <div className="flex flex-wrap items-center gap-3">
      <label className="flex items-center gap-2 text-sm text-muted-foreground">
        Cấu hình
        <select className={SELECT} value={config} onChange={(e) => pickConfig(e.target.value)}>
          {runs.map((r) => (
            <option key={r.config} value={r.config}>
              {r.config}
            </option>
          ))}
        </select>
      </label>
      <label className="flex items-center gap-2 text-sm text-muted-foreground">
        Cặp văn bản
        <select className={SELECT} value={docPair} onChange={(e) => onSelect(config, e.target.value)}>
          {pairs.map((p) => (
            <option key={p} value={p}>
              {p}
            </option>
          ))}
        </select>
      </label>
    </div>
  )
}
