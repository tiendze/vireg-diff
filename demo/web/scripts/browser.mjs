export async function connectBrowser(debugUrl) {
  const tab = await (await fetch(`${debugUrl}/json/new?about:blank`, { method: 'PUT' })).json()
  const { webSocketDebuggerUrl, id: tabId } = tab
  const ws = new WebSocket(webSocketDebuggerUrl)
  await new Promise((resolve, reject) => {
    ws.addEventListener('open', resolve, { once: true })
    ws.addEventListener('error', reject, { once: true })
  })
  let id = 0
  const pending = new Map()
  const listeners = new Set()
  ws.onmessage = ({ data }) => {
    const message = JSON.parse(data)
    if (message.id) {
      const request = pending.get(message.id)
      if (!request) return
      pending.delete(message.id)
      clearTimeout(request.timer)
      if (message.error) request.reject(new Error(message.error.message))
      else request.resolve(message.result)
    } else {
      for (const listener of listeners) listener(message)
    }
  }
  function call(method, params = {}) {
    return new Promise((resolve, reject) => {
      const requestId = ++id
      const timer = setTimeout(() => {
        pending.delete(requestId)
        reject(new Error(`Chrome command timed out: ${method}`))
      }, 30000)
      pending.set(requestId, { resolve, reject, timer })
      ws.send(JSON.stringify({ id: requestId, method, params }))
    })
  }
  async function evaluate(expression) {
    const result = await call('Runtime.evaluate', { expression, awaitPromise: true, returnByValue: true })
    if (result.exceptionDetails) throw new Error(result.exceptionDetails.exception?.description ?? result.exceptionDetails.text)
    return result.result.value
  }
  return {
    call, evaluate, listeners,
    async close() {
      ws.close()
      await fetch(`${debugUrl}/json/close/${tabId}`)
    },
  }
}

export async function waitFor(browser, expression, timeout = 15000) {
  const start = Date.now()
  while (Date.now() - start < timeout) {
    if (await browser.evaluate(`Boolean(${expression})`)) return
    await new Promise((resolve) => setTimeout(resolve, 30))
  }
  throw new Error(`Did not observe: ${expression}`)
}
