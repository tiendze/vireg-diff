import { afterEach, describe, expect, it, vi } from 'vitest'
import { getRun, listRuns } from './api'

afterEach(() => vi.unstubAllGlobals())

describe('demo API contract', () => {
  it('forwards a cancellation signal and keeps stale requests abortable', async () => {
    const transport = vi.fn((_url: string, init: RequestInit) => new Promise<Response>((_, reject) => {
      init.signal?.addEventListener('abort', () => reject(init.signal?.reason), { once: true })
    }))
    vi.stubGlobal('fetch', transport)
    const controller = new AbortController()
    const pending = getRun('full', 'p2', controller.signal)
    const rejection = expect(pending).rejects.toMatchObject({ name: 'AbortError' })
    controller.abort()
    await rejection
    expect(transport.mock.calls[0][1].signal).toBe(controller.signal)
  })

  it('rejects malformed successful payloads with a diagnostic message', async () => {
    vi.stubGlobal('fetch', async () => new Response(JSON.stringify([{ config: 'x', doc_pairs: [null] }])))
    await expect(listRuns()).rejects.toMatchObject({ status: 200, detail: expect.stringContaining('định dạng') })
  })

  it('preserves a server diagnostic on an unreadable artifact', async () => {
    vi.stubGlobal('fetch', async () => new Response(JSON.stringify({ detail: 'Dữ liệu đã lưu bị lỗi.' }), { status: 409 }))
    await expect(getRun('full', 'p2')).rejects.toMatchObject({ status: 409, detail: 'Dữ liệu đã lưu bị lỗi.' })
  })
})
