import type { Bundle, RunInfo, Step } from './types'
import { isBundle, isReplay, isRunList } from './contract'

export class ApiError extends Error {
  status: number
  detail: string

  constructor(status: number, detail: string) {
    super(detail)
    this.name = 'ApiError'
    this.status = status
    this.detail = detail
  }
}

async function request<T>(url: string, valid: (value: unknown) => value is T, init?: RequestInit): Promise<T> {
  const res = await fetch(url, init)
  let body: unknown
  try {
    body = await res.json()
  } catch (error) {
    if (init?.signal?.aborted || !(error instanceof SyntaxError)) throw error
  }
  if (res.ok) {
    if (valid(body)) return body
    throw new ApiError(res.status, 'Máy chủ trả về dữ liệu không đúng định dạng của demo.')
  }
  const detail = typeof body === 'object' && body !== null && 'detail' in body ? body.detail : undefined
  throw new ApiError(
    res.status,
    typeof detail === 'string' ? detail : `Yêu cầu thất bại (HTTP ${res.status})`,
  )
}

export function listRuns(signal?: AbortSignal): Promise<RunInfo[]> {
  return request('/api/runs', isRunList, { signal })
}

export function getRun(config: string, docPair: string, signal?: AbortSignal): Promise<Bundle> {
  return request(`/api/runs/${encodeURIComponent(config)}/${encodeURIComponent(docPair)}`,
    (value): value is Bundle => isBundle(value) && value.source !== 'upload' &&
      value.config === config && value.doc_pair === docPair, { signal })
}

export function analyze(oldFile: File, newFile: File, signal?: AbortSignal): Promise<Bundle & { steps: Step[] }> {
  const form = new FormData()
  form.append('old', oldFile)
  form.append('new', newFile)
  return request('/api/analyze', isReplay, { method: 'POST', body: form, signal })
}
