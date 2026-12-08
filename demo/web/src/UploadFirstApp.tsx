import { useState } from 'react'
import { AppShell } from './components/AppShell'
import { UploadPanel } from './components/UploadPanel'
import { Viewer } from './components/Viewer'
import { HEADER_BUTTON } from './styles'
import type { Bundle } from './types'

/** Opens on the upload screen; after an upload shows the result with its step strip. */
export function UploadFirstApp() {
  const [result, setResult] = useState<{ bundle: Bundle; n: number } | null>(null)
  const [replacing, setReplacing] = useState(false)
  const showPanel = result === null || replacing

  return (
    <AppShell
      header={
        result && !replacing ? (
          <>
            <p className="rounded border border-border bg-muted px-3 py-1 text-sm font-semibold">
              Kết quả · {result.bundle.doc_pair}
            </p>
            <button type="button" onClick={() => setReplacing(true)} className={`${HEADER_BUTTON} ml-auto`}>
              Tải lên văn bản khác
            </button>
          </>
        ) : undefined
      }
    >
      {showPanel ? (
        <UploadPanel
          landing={result === null}
          onResult={(bundle) => {
            setResult({ bundle, n: (result?.n ?? 0) + 1 })
            setReplacing(false)
          }}
          onCancel={result ? () => setReplacing(false) : undefined}
        />
      ) : (
        <Viewer bundle={result.bundle} bundleKey={`upload-${result.n}`} />
      )}
    </AppShell>
  )
}
