import { useEffect, useState, type ReactNode } from 'react'
import { getRun, listRuns } from './api'
import { AppShell } from './components/AppShell'
import { RunPicker } from './components/RunPicker'
import { UploadPanel } from './components/UploadPanel'
import { Viewer } from './components/Viewer'
import { FOCUS_RING, HEADER_BUTTON } from './styles'
import type { Bundle, RunInfo } from './types'
import { errorMessage } from './utils/errors'
import { itemIndex, itemLink, runLink } from './utils/runLocation'

type Load<T> = { status: 'loading' } | { status: 'error'; message: string } | { status: 'ready'; data: T }

type Pick = { config: string; docPair: string }

const SERVER_HINT = 'Máy chủ demo chạy bằng: uvicorn demo.api:create_default_app --factory (ở thư mục repo).'

function defaultPick(runs: RunInfo[], params: URLSearchParams): Pick | null {
  const config = params.get('config')
  const docPair = params.get('docPair')
  const run =
    runs.find((r) => r.config === config) ?? runs.find((r) => r.config === 'full_coverage_idf') ?? runs.find((r) => r.config === 'full') ?? runs[0]
  if (!run) return null
  return { config: run.config, docPair: docPair && run.doc_pairs.includes(docPair) ? docPair : run.doc_pairs.includes('p1') ? 'p1' : run.doc_pairs[0] }
}

function canonicalRun(pick: Pick) {
  const url = new URL(window.location.href)
  if (url.searchParams.get('config') !== pick.config || url.searchParams.get('docPair') !== pick.docPair) {
    window.history.replaceState(null, '', runLink(url, pick.config, pick.docPair))
  }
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

export function RunBrowserApp() {
  const [runs, setRuns] = useState<Load<RunInfo[]>>({ status: 'loading' })
  const [pick, setPick] = useState<Pick | null>(null)
  const [run, setRun] = useState<{ key: string; result: Load<Bundle> } | null>(null)
  const [upload, setUpload] = useState<{ bundle: Bundle; n: number } | null>(null)
  const [uploading, setUploading] = useState(false)
  const [revision, setRevision] = useState(0)
  const [listAttempt, setListAttempt] = useState(0)
  const [runAttempt, setRunAttempt] = useState(0)

  useEffect(() => {
    const request = new AbortController()
    listRuns(request.signal).then(
      (data) => {
        if (request.signal.aborted) return
        setRuns({ status: 'ready', data })
        const initial = defaultPick(data, new URLSearchParams(window.location.search))
        if (initial) canonicalRun(initial)
        setPick(initial)
      },
      (err) => { if (!request.signal.aborted) setRuns({ status: 'error', message: errorMessage(err) }) },
    )
    return () => request.abort()
  }, [listAttempt])

  useEffect(() => {
    if (runs.status !== 'ready') return
    function onPopState() {
      if (runs.status !== 'ready') return
      const next = defaultPick(runs.data, new URLSearchParams(window.location.search))
      if (next) canonicalRun(next)
      setPick((previous) => previous?.config === next?.config && previous?.docPair === next?.docPair ? previous : next)
      setRevision((value) => value + 1)
      setUploading(false)
      setUpload(null)
    }
    window.addEventListener('popstate', onPopState)
    return () => window.removeEventListener('popstate', onPopState)
  }, [runs])

  useEffect(() => {
    if (!pick) return
    const request = new AbortController()
    const key = `${pick.config}/${pick.docPair}`
    getRun(pick.config, pick.docPair, request.signal).then(
      (data) => { if (!request.signal.aborted) setRun({ key, result: { status: 'ready', data } }) },
      (err) => { if (!request.signal.aborted) setRun({ key, result: { status: 'error', message: errorMessage(err) } }) },
    )
    return () => request.abort()
  }, [pick, runAttempt])

  function selectRun(config: string, docPair: string) {
    setUpload(null)
    setUploading(false)
    if (pick?.config === config && pick.docPair === docPair) return
    const url = runLink(new URL(window.location.href), config, docPair)
    window.history.pushState(null, '', url)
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
        savedHref={pick ? runLink(new URL(window.location.href), pick.config, pick.docPair).href : undefined}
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
        <button type="button" className={HEADER_BUTTON} onClick={() => {
          setRuns({ status: 'loading' })
          setListAttempt((value) => value + 1)
        }}>Thử tải lại</button>
      </Notice>
    )
  } else if (!pick) {
    main = (
      <Notice title="Chưa có kết quả chạy nào để hiển thị.">
        <p>
          Cần có cây văn bản <span className="font-mono">data/parsed/&lt;cặp&gt;/old.tree.json</span>,{' '}
          <span className="font-mono">new.tree.json</span> và kết quả chạy{' '}
          <span className="font-mono">runs/&lt;cấu hình&gt;/&lt;cặp&gt;/verified.jsonl</span> (hoặc{' '}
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
        <button type="button" className={HEADER_BUTTON} onClick={() => {
          setRun(null)
          setRunAttempt((value) => value + 1)
        }}>Thử tải lại</button>
      </Notice>
    )
  } else {
    const bundle = current.data
    const params = new URLSearchParams(window.location.search)
    main = <Viewer key={`${pickKey}/${revision}`} bundle={bundle} bundleKey={pickKey}
      initialIndex={itemIndex(params, bundle.changes)} initialNode={params.get('node')}
      onLocation={(index, node) => {
        const old = new URL(window.location.href)
        const next = itemLink(old, bundle.changes, index, node)
        if (next.href !== old.href) window.history.pushState(null, '', next)
      }} />
  }

  return (
    <AppShell
      mode="runs"
      header={
        <>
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
            className={`${HEADER_BUTTON} ml-auto`}
          >
            Tải lên 2 văn bản
          </button>
        </>
      }
    >
      {main}
    </AppShell>
  )
}
