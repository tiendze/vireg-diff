import { useEffect, useState, type ReactNode } from 'react'
import { getRun, listRuns } from './api'
import { ChangeDetail } from './components/ChangeDetail'
import { ChangeList } from './components/ChangeList'
import { DocPane } from './components/DocPane'
import { RunPicker } from './components/RunPicker'
import { StepList, UploadPanel } from './components/UploadPanel'
import { FOCUS_RING, SIDE_NAME } from './styles'
import type { Bundle, RunInfo } from './types'
import { errorMessage } from './utils/errors'

type Load<T> = { status: 'loading' } | { status: 'error'; message: string } | { status: 'ready'; data: T }

type Pick = { config: string; docPair: string }

const SERVER_HINT = 'Máy chủ demo chạy bằng: uvicorn demo.api:create_default_app --factory (ở thư mục repo).'

function defaultPick(runs: RunInfo[]): Pick | null {
  const run = runs.find((r) => r.config === 'full') ?? runs[0]
  if (!run) return null
  return { config: run.config, docPair: run.doc_pairs.includes('p1') ? 'p1' : run.doc_pairs[0] }
}

function Notice({ title, children, error = false }: { title: string; children?: ReactNode; error?: boolean }) {
  return (
    <div className="flex min-h-0 flex-1 items-center justify-center p-6">
      <div
        role={error ? 'alert' : 'status'}
        className={`max-w-xl rounded-lg border p-6 text-sm ${error ? 'border-l-4 border-error-soft border-l-error bg-error-soft' : 'border-border bg-card'}`}
      >
        <p className="font-semibold">{title}</p>
        {children && <div className="mt-2 space-y-1 text-muted-foreground [overflow-wrap:anywhere]">{children}</div>}
      </div>
    </div>
  )
}

const NO_SPANS: [number, number][] = []

function Viewer({ bundle, bundleKey }: { bundle: Bundle; bundleKey: string }) {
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

function App() {
  const [runs, setRuns] = useState<Load<RunInfo[]>>({ status: 'loading' })
  const [pick, setPick] = useState<Pick | null>(null)
  const [run, setRun] = useState<{ key: string; result: Load<Bundle> } | null>(null)
  const [upload, setUpload] = useState<{ bundle: Bundle; n: number } | null>(null)
  const [uploading, setUploading] = useState(false)

  useEffect(() => {
    let live = true
    listRuns().then(
      (data) => {
        if (!live) return
        setRuns({ status: 'ready', data })
        setPick(defaultPick(data))
      },
      (err) => live && setRuns({ status: 'error', message: errorMessage(err) }),
    )
    return () => {
      live = false
    }
  }, [])

  useEffect(() => {
    if (!pick) return
    let live = true
    const key = `${pick.config}/${pick.docPair}`
    getRun(pick.config, pick.docPair).then(
      (data) => live && setRun({ key, result: { status: 'ready', data } }),
      (err) => live && setRun({ key, result: { status: 'error', message: errorMessage(err) } }),
    )
    return () => {
      live = false
    }
  }, [pick])

  function selectRun(config: string, docPair: string) {
    setUpload(null)
    setUploading(false)
    setPick({ config, docPair })
  }

  const pickKey = pick ? `${pick.config}/${pick.docPair}` : ''
  // a result for another pick means the current one is still loading
  const current: Load<Bundle> = run?.key === pickKey ? run.result : { status: 'loading' }

  let main: ReactNode
  if (uploading) {
    main = (
      <UploadPanel
        onResult={(bundle) => {
          setUpload({ bundle, n: (upload?.n ?? 0) + 1 })
          setUploading(false)
        }}
        onCancel={() => setUploading(false)}
      />
    )
  } else if (upload) {
    main = <Viewer bundle={upload.bundle} bundleKey={`upload-${upload.n}`} />
  } else if (runs.status === 'loading') {
    main = <Notice title="Đang tải danh sách kết quả chạy…" />
  } else if (runs.status === 'error') {
    main = (
      <Notice title="Không tải được danh sách kết quả chạy." error>
        <p>{runs.message}</p>
        <p>{SERVER_HINT}</p>
      </Notice>
    )
  } else if (!pick) {
    main = (
      <Notice title="Chưa có kết quả chạy nào để hiển thị.">
        <p>
          Cần có cây văn bản <span className="font-mono">data/parsed/&lt;cặp&gt;/old.tree.json</span>,{' '}
          <span className="font-mono">new.tree.json</span> và kết quả chạy{' '}
          <span className="font-mono">runs/full/&lt;cặp&gt;/verified.jsonl</span> (hoặc{' '}
          <span className="font-mono">changes.jsonl</span>). Xem demo/README.md.
        </p>
      </Notice>
    )
  } else if (current.status === 'loading') {
    main = <Notice title={`Đang tải ${pick.config} / ${pick.docPair}…`} />
  } else if (current.status === 'error') {
    main = (
      <Notice title={`Không mở được ${pick.config} / ${pick.docPair}.`} error>
        <p>{current.message}</p>
      </Notice>
    )
  } else {
    main = <Viewer bundle={current.data} bundleKey={pickKey} />
  }

  return (
    <div className="flex h-dvh flex-col overflow-hidden">
      <header className="flex min-h-14 shrink-0 flex-wrap items-center gap-x-6 gap-y-2 border-b border-border bg-card px-6 py-2">
        <h1 className="text-lg font-bold tracking-tight">ViReg-Diff</h1>
        {runs.status === 'ready' && pick && (
          <RunPicker runs={runs.data} config={pick.config} docPair={pick.docPair} onSelect={selectRun} />
        )}
        {upload && !uploading && (
          <p className="flex items-center gap-2 rounded border border-border bg-muted px-3 py-1 text-sm">
            <span className="font-semibold">Kết quả tải lên · {upload.bundle.doc_pair}</span>
            <button
              type="button"
              onClick={() => setUpload(null)}
              className={`cursor-pointer rounded px-1 text-muted-foreground underline underline-offset-2 hover:text-foreground ${FOCUS_RING}`}
            >
              Đóng
            </button>
          </p>
        )}
        <button
          type="button"
          onClick={() => setUploading(true)}
          disabled={uploading}
          className={`ml-auto h-9 cursor-pointer rounded bg-primary px-4 text-sm font-semibold text-on-primary transition-opacity duration-150 hover:opacity-90 disabled:cursor-not-allowed disabled:opacity-50 motion-reduce:transition-none ${FOCUS_RING}`}
        >
          Tải lên 2 văn bản
        </button>
      </header>
      <main className="flex min-h-0 flex-1 flex-col">{main}</main>
    </div>
  )
}

export default App
