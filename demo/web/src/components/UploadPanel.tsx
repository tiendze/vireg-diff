import { useEffect, useRef, useState } from 'react'
import { analyze, ApiError } from '../api'
import { FOCUS_RING } from '../styles'
import type { Bundle, Step } from '../types'
import { errorMessage } from '../utils/errors'

const ACCEPT = '.docx,.html,.htm,.pdf,.txt'
const MAX_FILE_BYTES = 20 * 1024 * 1024

const STEP_NAME: Record<string, string> = {
  parse: 'Phân tích cấu trúc',
  match: 'Ghép cặp',
  classify: 'Phân loại',
  verify: 'Kiểm chứng',
}

function Spinner() {
  return (
    <svg aria-hidden="true" viewBox="0 0 16 16" className="size-4 shrink-0 motion-safe:animate-spin" fill="none">
      <circle cx="8" cy="8" r="6" stroke="currentColor" strokeOpacity="0.3" strokeWidth="2" />
      <path d="M14 8a6 6 0 0 0-6-6" stroke="currentColor" strokeWidth="2" strokeLinecap="round" />
    </svg>
  )
}

/** The pipeline steps reported by POST /api/analyze. */
export function StepList({ steps }: { steps: Step[] }) {
  return (
    <ol className="flex flex-wrap gap-x-6 gap-y-1 text-sm">
      {steps.map((s, i) => (
        <li key={i} className="min-w-0 [overflow-wrap:anywhere]">
          <span className="font-semibold">{STEP_NAME[s.name] ?? s.name}</span>{' '}
          <span className="text-xs text-muted-foreground">
            {s.detail}{s.name === 'match' ? ' đã lưu' : ''}
            {s.name === 'classify' || s.name === 'verify' ? ' phát lại từ bộ nhớ đệm' : ''}
          </span>
        </li>
      ))}
    </ol>
  )
}

function FilePicker({ id, label, disabled, onChange }: { id: string; label: string; disabled: boolean; onChange: (f: File | null) => void }) {
  return (
    <div className="min-w-0 rounded-lg border border-border bg-background p-3">
      <label htmlFor={id} className="block text-sm font-semibold">
        {label}
      </label>
      <input
        id={id}
        type="file"
        disabled={disabled}
        accept={ACCEPT}
        onChange={(e) => onChange(e.target.files?.[0] ?? null)}
        className={`mt-1 block w-full cursor-pointer rounded border border-border bg-card text-sm file:mr-3 file:cursor-pointer file:border-0 file:border-r file:border-border file:bg-muted file:px-3 file:py-2 file:font-medium ${FOCUS_RING}`}
      />
    </div>
  )
}

type Props = {
  onResult: (bundle: Bundle) => void
  /** Omitted on the landing screen, where there is nothing to go back to. */
  onCancel?: () => void
  /** First screen of the app: centered, with an introductory heading. */
  landing?: boolean
  savedHref?: string
}

/** Upload an old and a new version and analyze them from the LLM cache. */
export function UploadPanel({ onResult, onCancel, landing = false, savedHref = './?runs' }: Props) {
  const [oldFile, setOldFile] = useState<File | null>(null)
  const [newFile, setNewFile] = useState<File | null>(null)
  const [running, setRunning] = useState(false)
  const [error, setError] = useState<string | null>(null)
  const [missingReplay, setMissingReplay] = useState(false)
  const requestRef = useRef<AbortController | null>(null)

  useEffect(() => () => requestRef.current?.abort(), [])

  function stopWaiting() {
    requestRef.current?.abort()
    requestRef.current = null
    setRunning(false)
  }

  async function run() {
    if (!oldFile || !newFile) return
    setMissingReplay(false)
    if (oldFile.size > MAX_FILE_BYTES || newFile.size > MAX_FILE_BYTES) {
      setError(`File bản ${oldFile.size > MAX_FILE_BYTES ? 'cũ' : 'mới'} vượt quá giới hạn 20 MiB.`)
      return
    }
    const request = new AbortController()
    requestRef.current = request
    setRunning(true)
    setError(null)
    try {
      const bundle = await analyze(oldFile, newFile, request.signal)
      if (!request.signal.aborted) onResult(bundle)
    } catch (err) {
      if (request.signal.aborted) return
      const message = errorMessage(err)
      setError(err instanceof ApiError && err.status === 409
        ? message.replace(/kết quả LLM trong cache/i, 'kết quả mô hình trong bộ nhớ đệm')
        : message)
      setMissingReplay(err instanceof ApiError && err.status === 409)
      setRunning(false)
    } finally {
      if (requestRef.current === request) requestRef.current = null
    }
  }

  return (
    <div className={`flex min-h-0 flex-1 overflow-y-auto p-6 ${landing ? '' : 'items-start'}`}>
      <section
        aria-labelledby="upload-title"
        className={`w-full max-w-2xl rounded-2xl border border-border bg-card shadow-sm ${landing ? 'm-auto p-8' : 'mx-auto p-6'}`}
      >
        <h2 id="upload-title" className={`font-semibold ${landing ? 'text-xl' : 'text-lg'}`}>
          {landing ? 'So sánh hai phiên bản văn bản quy định' : 'Tải lên hai phiên bản văn bản'}
        </h2>
        {landing && (
          <p className="mt-1 text-sm text-muted-foreground">
            Chọn bản cũ và bản mới của cùng một văn bản, rồi bấm Phân tích.
          </p>
        )}
        <div className="mt-4 rounded-lg border border-border bg-primary-soft px-4 py-3 text-sm leading-relaxed">
          <p>Chỉ hỗ trợ các cặp <strong>p1–p5</strong> đã chuẩn bị. Chọn đúng thứ tự bản cũ và bản mới.</p>
          <p className="mt-1 text-muted-foreground" title="cache-only">Phát lại kết quả LLM đã lưu. Mỗi file tối đa 20 MiB.</p>
        </div>
        <p className="mt-3 text-xs text-muted-foreground">Định dạng: .docx, .html, .htm, .pdf, .txt.</p>

        <div className="mt-5 grid gap-4 sm:grid-cols-2">
          <FilePicker id="upload-old" label="Bản cũ" disabled={running} onChange={(f) => { setOldFile(f); setError(null); setMissingReplay(false) }} />
          <FilePicker id="upload-new" label="Bản mới" disabled={running} onChange={(f) => { setNewFile(f); setError(null); setMissingReplay(false) }} />
        </div>

        <div className="mt-6 flex flex-wrap items-center gap-3">
          <button
            type="button"
            onClick={run}
            disabled={!oldFile || !newFile || running}
            aria-describedby={error ? 'upload-error' : undefined}
            className={`inline-flex h-10 cursor-pointer items-center gap-2 rounded bg-primary px-4 text-sm font-semibold text-on-primary transition-opacity duration-150 hover:opacity-90 disabled:cursor-not-allowed disabled:opacity-50 motion-reduce:transition-none ${FOCUS_RING}`}
          >
            {running && <Spinner />}
            {running ? 'Đang chạy…' : 'Phân tích'}
          </button>
          {running && (
            <button type="button" onClick={stopWaiting}
              className={`h-10 cursor-pointer rounded border border-border px-4 text-sm font-medium hover:bg-muted ${FOCUS_RING}`}>
              Dừng chờ
            </button>
          )}
          {onCancel && (
            <button
              type="button"
              onClick={onCancel}
              disabled={running}
              className={`h-10 cursor-pointer rounded border border-border px-4 text-sm font-medium hover:bg-muted disabled:cursor-not-allowed disabled:opacity-50 ${FOCUS_RING}`}
            >
              Quay lại
            </button>
          )}
          {!running && (!oldFile || !newFile) && (
            <p className="text-sm text-muted-foreground">Chọn đủ bản cũ và bản mới để chạy.</p>
          )}
        </div>
        <div aria-live="polite" className="sr-only">
          {running ? 'Đang phân tích hai văn bản' : ''}
        </div>
        {error && (
          <div
            id="upload-error"
            role="alert"
            className="mt-4 rounded border border-l-4 border-error-soft border-l-error bg-error-soft p-3 text-sm [overflow-wrap:anywhere]"
          >
            {missingReplay && <p className="font-semibold">Chưa đủ dữ liệu để phát lại.</p>}
            <p>{error}</p>
            {missingReplay && <p className="mt-2">
              Bạn có thể mở bản phân tích có sẵn.{' '}
              <a href={savedHref} className={`font-semibold text-primary underline underline-offset-2 ${FOCUS_RING}`}>Mở kết quả đã lưu</a>
            </p>}
          </div>
        )}
      </section>
    </div>
  )
}
