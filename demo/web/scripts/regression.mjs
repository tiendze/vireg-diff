import assert from 'node:assert/strict'
import { spawn } from 'node:child_process'
import { mkdtemp, readFile, rm } from 'node:fs/promises'
import { tmpdir } from 'node:os'
import { join } from 'node:path'
import { connectBrowser, waitFor } from './browser.mjs'

const port = process.env.DEMO_BROWSER_PORT ?? '8765'
const base = `http://127.0.0.1:${port}`
const python = process.env.DEMO_PYTHON ?? 'python'
const server = spawn(python, ['-X', 'utf8', '-m', 'tests.demo.browser_app', '--port', port], { stdio: 'inherit' })
let chrome
let profile
let browser

async function ready(probe, label) {
  const deadline = Date.now() + 15000
  while (Date.now() < deadline) {
    const value = await probe().catch(() => null)
    if (value) return value
    await new Promise((resolve) => setTimeout(resolve, 100))
  }
  throw new Error(`${label} did not start`)
}

try {
  await ready(async () => (await fetch(`${base}/api/runs`)).ok, 'Fixture server')
  let debug = process.env.DEMO_DEBUG_URL
  if (!debug) {
    profile = await mkdtemp(join(tmpdir(), 'vireg-chrome-'))
    chrome = spawn(process.env.DEMO_CHROME ?? 'google-chrome', [
      '--headless=new', '--disable-gpu', '--no-sandbox', '--disable-dev-shm-usage',
      '--remote-debugging-port=0', `--user-data-dir=${profile}`, 'about:blank',
    ], { stdio: 'ignore' })
    chrome.on('error', (error) => console.error(error.message))
    const endpoint = await ready(() => readFile(join(profile, 'DevToolsActivePort'), 'utf8'), 'Chrome')
    debug = `http://127.0.0.1:${endpoint.split('\n')[0]}`
  }
  browser = await connectBrowser(debug)
  const { call, evaluate, listeners } = browser
  await call('Page.enable')
  await call('Network.enable')
  await call('Network.setCacheDisabled', { cacheDisabled: true })
  await call('Fetch.enable', { patterns: [{ urlPattern: '*' }] })
  const external = []
  let holdReplay = false
  let pausedReplay
  listeners.add(({ method, params }) => {
    if (method !== 'Fetch.requestPaused') return
    const requestId = params.requestId
    if (new URL(params.request.url).origin === base) {
      if (holdReplay && params.request.url.endsWith('/api/analyze')) pausedReplay = requestId
      else void call('Fetch.continueRequest', { requestId })
    }
    else {
      external.push(params.request.url)
      void call('Fetch.failRequest', { requestId, errorReason: 'BlockedByClient' })
    }
  })
  await call('Emulation.setDeviceMetricsOverride', { width: 1366, height: 768, deviceScaleFactor: 1, mobile: false })
  await call('Emulation.setEmulatedMedia', { features: [{ name: 'prefers-reduced-motion', value: 'reduce' }] })
  const bundle = await (await fetch(`${base}/api/runs/t/toy`)).json()
  const argumentsFor = (condition) => JSON.stringify(condition)
  const click = (selector) => evaluate(`document.querySelector(${JSON.stringify(selector)}).click()`)
  const nav = new URL('/?runs&config=t&docPair=toy', base)
  nav.searchParams.set('change', bundle.changes[1].pair_id)
  nav.searchParams.set('occurrence', '2')
  await call('Page.navigate', { url: nav.href })
  await waitFor(browser, 'document.querySelector(\'li[data-index="1"] button[aria-pressed="true"]\')')
  assert.equal(await evaluate('document.querySelectorAll("[data-document-text]")[0].textContent'), bundle.old.text)
  assert.equal(await evaluate('document.querySelectorAll("[data-document-text]")[1].textContent'), bundle.new.text)
  assert.equal(await evaluate('document.fonts.ready.then(() => [...document.fonts].some(f => f.family.includes("Be Vietnam Pro") && f.status === "loaded"))'), true)
  assert.deepEqual(external, [])
  console.log('PASS offline font/resources, duplicate pair ID, exact full text')

  await evaluate('document.querySelectorAll("[role=tab]")[0].focus()')
  await call('Input.dispatchKeyEvent', { type: 'keyDown', key: 'ArrowRight', code: 'ArrowRight', windowsVirtualKeyCode: 39 })
  await call('Input.dispatchKeyEvent', { type: 'keyUp', key: 'ArrowRight', code: 'ArrowRight', windowsVirtualKeyCode: 39 })
  await waitFor(browser, 'document.querySelector(\'[role="tab"][aria-selected="true"]\').textContent.includes("Trích dẫn")')
  const panel = await evaluate('document.querySelector("[role=tabpanel]:not([hidden])").textContent')
  assert.match(panel, /Không khớp nguồn/u)
  assert.match(panel, /không định vị được/u)
  await click('[role=tabpanel]:not([hidden]) li button')
  await waitFor(browser, 'document.querySelector("mark[data-highlight=target]")')
  assert.equal(await evaluate('document.querySelector("mark[data-highlight=target]").textContent'), '14 tín chỉ')
  console.log('PASS keyboard tabs, broken/unlocated quotes, supplementary Unicode offsets')

  await click('li[data-index="2"] button')
  await evaluate('document.querySelectorAll("main [role=group] button")[2].click()')
  await waitFor(browser, 'document.querySelector("mark[data-highlight=removed],mark[data-highlight=added]")')
  assert.equal(await evaluate('document.querySelector("[data-document-text]").textContent'), bundle.old.text)
  await evaluate(`(() => {
    const original = URL.createObjectURL.bind(URL);
    URL.createObjectURL = blob => { blob.text().then(text => window.exported = JSON.parse(text)); return original(blob) };
    HTMLAnchorElement.prototype.click = function () {};
    Array.from(document.querySelectorAll('summary')).find(x => x.textContent === 'Xuất báo cáo').click();
    const scope = document.querySelector('select:has(option[value="selected"])');
    scope.value = 'selected'; scope.dispatchEvent(new Event('change', { bubbles: true }));
  })()`)
  await evaluate('Array.from(document.querySelectorAll("main details button")).find(x => x.textContent === "JSON").click()')
  await waitFor(browser, 'window.exported')
  const exported = await evaluate('window.exported')
  assert.deepEqual(exported.results.map((result) => result.change), [bundle.changes[2]])
  assert.equal(exported.documents.old.text, bundle.old.text)
  await click('li[data-index="3"] button')
  await waitFor(browser, 'document.querySelector(\'li[data-index="3"] button[aria-pressed="true"]\') && document.querySelector("mark[data-highlight=removed],mark[data-highlight=added]")')
  assert.equal(await evaluate('document.querySelectorAll("[data-document-text]")[1].textContent'), bundle.new.text)
  console.log('PASS split and merge text diff, selected export')

  await call('Page.navigate', { url: `${base}/?runs&config=broken&docPair=toy` })
  await waitFor(browser, 'document.querySelector("[role=alert]")?.textContent.includes("verified.jsonl")')
  await call('Page.navigate', { url: base })
  await waitFor(browser, 'document.querySelector("#upload-old")')
  await evaluate(`(() => {
    const texts = ${argumentsFor([bundle.old.text, bundle.new.text])};
    for (const [index, side] of ['old', 'new'].entries()) {
      const target = document.querySelector('#upload-' + side);
      const files = new DataTransfer();
      files.items.add(new File([texts[index]], side + '.txt', { type: 'text/plain' }));
      target.files = files.files;
      target.dispatchEvent(new Event('change', { bubbles: true }));
    }
  })()`)
  const submit = 'Array.from(document.querySelectorAll("main button")).find(x => x.textContent === "Phân tích").click()'
  holdReplay = true
  await evaluate(submit)
  await ready(async () => pausedReplay, 'Paused replay')
  await evaluate('Array.from(document.querySelectorAll("main button")).find(x => x.textContent.includes("Dừng chờ")).click()')
  await waitFor(browser, '!document.querySelector("#upload-error") && Array.from(document.querySelectorAll("main button")).some(x => x.textContent.trim() === "Phân tích" && !x.disabled)')
  holdReplay = false
  await call('Fetch.failRequest', { requestId: pausedReplay, errorReason: 'Aborted' }).catch(() => {})
  console.log('PASS cancel pending replay without rendering a stale error')
  await evaluate(submit)
  await waitFor(browser, 'document.querySelector("#upload-error a")')
  assert.match(await evaluate('document.querySelector("#upload-error").textContent'), /bộ nhớ đệm/u)
  await click('#upload-error a')
  await waitFor(browser, 'document.querySelector("header select")')
  assert.deepEqual(external, [])
  console.log('PASS damaged artifact diagnostic, real cache-only miss and saved-results recovery')
} finally {
  if (browser) await browser.close()
  if (chrome) {
    chrome.kill()
    if (chrome.exitCode === null && chrome.signalCode === null) {
      await new Promise((resolve) => chrome.once('exit', resolve))
    }
  }
  server.kill()
  if (profile) await rm(profile, { recursive: true, force: true, maxRetries: 3 })
}
