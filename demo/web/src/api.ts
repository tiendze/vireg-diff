import type { Bundle, RunInfo, Step } from './types'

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

async function request<T>(url: string, init?: RequestInit): Promise<T> {
  const res = await fetch(url, init)
  if (res.ok) return (await res.json()) as T
  let detail: unknown
  try {
    detail = ((await res.json()) as { detail?: unknown }).detail
  } catch {
    // body is not JSON (e.g. the proxy cannot reach the backend)
  }
  throw new ApiError(
    res.status,
    typeof detail === 'string' ? detail : `Yêu cầu thất bại (HTTP ${res.status})`,
  )
}

export function listRuns(): Promise<RunInfo[]> {
  return request('/api/runs')
}

export function getRun(config: string, docPair: string): Promise<Bundle> {
  return request(`/api/runs/${encodeURIComponent(config)}/${encodeURIComponent(docPair)}`)
}

export function analyze(oldFile: File, newFile: File): Promise<Bundle & { steps: Step[] }> {
  const form = new FormData()
  form.append('old', oldFile)
  form.append('new', newFile)
  return request('/api/analyze', { method: 'POST', body: form })
}
