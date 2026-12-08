import { useEffect, useRef, useState } from 'react'
import { analyze } from '../api'
import { FOCUS_RING } from '../styles'
import type { Bundle, Step } from '../types'
import { errorMessage } from '../utils/errors'

const ACCEPT = '.docx,.html,.htm,.pdf,.txt'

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
          <span className="font-mono text-xs text-muted-foreground">({s.name})</span>: {s.detail}
        </li>
      ))}
    </ol>
  )
}

function FilePicker({ id, label, autoFocus, onChange }: { id: string; label: string; autoFocus?: boolean; onChange: (f: File | null) => void }) {
  return (
    <div className="min-w-0">
      <label htmlFor={id} className="block text-sm font-semibold">
        {label}
      </label>
      <input
        id={id}
        type="file"
        autoFocus={autoFocus}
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
}

/** Upload an old and a new version and analyze them from the LLM cache. */
export function UploadPanel({ onResult, onCancel, landing = false }: Props) {
  const [oldFile, setOldFile] = useState<File | null>(null)
  const [newFile, setNewFile] = useState<File | null>(null)
  const [running, setRunning] = useState(false)
  const [error, setError] = useState<string | null>(null)
  const mounted = useRef(true)

  useEffect(() => {
    mounted.current = true
    return () => {
      mounted.current = false
    }
  }, [])

  async function run() {
    if (!oldFile || !newFile) return
    setRunning(true)
    setError(null)
    try {
      const bundle = await analyze(oldFile, newFile)
      // the user may have left the panel (picked a run) while this was running
      if (mounted.current) onResult(bundle)
    } catch (err) {
      if (!mounted.current) return
      setError(errorMessage(err))
      setRunning(false)
    }
  }

  return (
    <div className={`flex min-h-0 flex-1 overflow-y-auto p-6 ${landing ? '' : 'items-start'}`}>
      <section
        aria-labelledby="upload-title"
        className={`w-full max-w-2xl rounded-lg border border-border bg-card shadow-sm ${landing ? 'm-auto p-8' : 'mx-auto p-6'}`}
      >
        <h2 id="upload-title" className={`font-semibold ${landing ? 'text-xl' : 'text-lg'}`}>
          {landing ? 'So sánh hai phiên bản văn bản quy định' : 'Tải lên hai phiên bản văn bản'}
        </h2>
        {landing && (
          <p className="mt-1 text-sm text-muted-foreground">
            Chọn bản cũ và bản mới của cùng một văn bản, rồi bấm Phân tích.
          </p>
        )}
        <p className="mt-1 text-sm text-muted-foreground">Định dạng: .docx, .html, .htm, .pdf, .txt.</p>

        <div className="mt-5 grid gap-4 sm:grid-cols-2">
          <FilePicker id="upload-old" label="Bản cũ" autoFocus onChange={(f) => { setOldFile(f); setError(null) }} />
          <FilePicker id="upload-new" label="Bản mới" onChange={(f) => { setNewFile(f); setError(null) }} />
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
          <p
            id="upload-error"
            role="alert"
            className="mt-4 rounded border border-l-4 border-error-soft border-l-error bg-error-soft p-3 text-sm [overflow-wrap:anywhere]"
          >
            {error}
          </p>
        )}
      </section>
    </div>
  )
}
