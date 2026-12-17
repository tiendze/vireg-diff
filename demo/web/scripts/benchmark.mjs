import { readdir, writeFile } from 'node:fs/promises'
import { resolve } from 'node:path'
import { cpus, platform, release, totalmem } from 'node:os'
import { connectBrowser, waitFor } from './browser.mjs'

const [base, debugUrl, output] = process.argv.slice(2)
if (!base || !debugUrl || !output) throw new Error('Usage: node benchmark.mjs BASE_URL DEBUG_URL OUTPUT_JSON')
const url = new URL(base)
const browser = await connectBrowser(debugUrl)
const { call, evaluate } = browser
const config = 'full_coverage_idf'
const measured = 3
const pairs = []
const version = await call('Browser.getVersion')
const knownQueries = { p1: 'Điều 1', p2: 'Điều 15', p3: 'Điều 1', p4: 'Điều 1', p5: 'Điều 1' }

try {
  await call('Network.enable')
  await call('Page.enable')
  await call('Network.setCacheDisabled', { cacheDisabled: true })
  await call('Emulation.setDeviceMetricsOverride', { width: 1366, height: 768, deviceScaleFactor: 1, mobile: false })
  await call('Emulation.setEmulatedMedia', { features: [{ name: 'prefers-reduced-motion', value: 'reduce' }] })
  await call('Page.addScriptToEvaluateOnNewDocument', { source: `
    const fetchOriginal = window.fetch.bind(window);
    window.fetch = async (...args) => {
      const start = performance.now();
      const response = await fetchOriginal(...args);
      if (/^\\/api\\/runs\\//.test(String(args[0])) || args[0] === '/api/analyze') {
        const parse = response.json.bind(response);
        response.json = async () => {
          const data = await parse();
          window.bundleReceived = performance.now();
          window.bundleLoad = window.bundleReceived - start;
          return data;
        };
      }
      return response;
    };
    const observer = new MutationObserver(() => {
      if (window.bundleReceived === undefined || !document.querySelector('[data-document-text]') || window.render !== undefined) return;
      requestAnimationFrame(() => requestAnimationFrame(() => { window.render = performance.now() - window.bundleReceived; }));
      observer.disconnect();
    });
    observer.observe(document, { childList: true, subtree: true });
    window.measure = async (action, ready) => {
      const start = performance.now();
      action();
      while (!ready()) {
        if (performance.now() - start > 10000) throw Error('Timed operation did not settle');
        await new Promise(requestAnimationFrame);
      }
      await new Promise(requestAnimationFrame);
      await new Promise(requestAnimationFrame);
      return performance.now() - start;
    };
  ` })
  for (const [docPair, query] of Object.entries(knownQueries)) {
    const row = { docPair, samples: [], replay: [] }
    const endpoint = new URL(`/api/runs/${config}/${docPair}`, url)
    const raw = await (await fetch(endpoint)).text()
    const bundle = JSON.parse(raw)
    row.bytes = Buffer.byteLength(raw)
    row.changes = bundle.changes.length
    row.nodes = bundle.old.nodes.length + bundle.new.nodes.length
    const nav = new URL('/?runs', url)
    nav.searchParams.set('config', config)
    nav.searchParams.set('docPair', docPair)
    for (let i = 0; i <= measured; i++) {
      nav.searchParams.set('sample', String(i))
      await call('Page.navigate', { url: nav.href })
      try {
        await waitFor(browser, `window.render !== undefined && document.querySelector('main h2')?.textContent.includes('${docPair}')`)
      } catch (error) {
        console.error(await evaluate(`({ url: location.href, received: window.bundleReceived, render: window.render, text: document.body?.innerText.slice(0, 650) })`))
        throw error
      }
      const sample = await evaluate(`(async () => {
        const { bundleLoad, render } = window;
        const search = document.querySelector('aside input[type=search]');
        const count = () => document.querySelector('aside [aria-live]').textContent;
        const before = count();
        const input = value => {
          Object.getOwnPropertyDescriptor(HTMLInputElement.prototype, 'value').set.call(search, value);
          search.dispatchEvent(new Event('input', { bubbles: true }));
        };
        const searchMs = await measure(() => input(${JSON.stringify(query)}), () => count() !== before);
        await measure(() => input(''), () => count() === before);
        const filter = document.querySelector('button[aria-label^="Lọc thêm mới"]');
        const filterMs = await measure(() => filter.click(), () => filter.getAttribute('aria-pressed') === 'true' && count() !== before);
        await measure(() => filter.click(), () => count() === before);
        const first = document.querySelector('aside li button');
        const selectMs = await measure(() => first.click(), () => first.getAttribute('aria-pressed') === 'true' && document.querySelector('[role=tab]'));
        const diff = Array.from(document.querySelectorAll('[aria-label="Chế độ tô văn bản"] button')).at(-1);
        const diffMs = await measure(() => diff.click(), () => diff.getAttribute('aria-pressed') === 'true');
        const summary = Array.from(document.querySelectorAll('main summary')).find(x => x.textContent === 'Xuất báo cáo');
        summary.click();
        const create = URL.createObjectURL.bind(URL);
        let queued;
        URL.createObjectURL = blob => { queued = performance.now(); return create(blob) };
        HTMLAnchorElement.prototype.click = function () {};
        const exportStart = performance.now();
        Array.from(summary.parentElement.querySelectorAll('button')).find(b => b.textContent === 'JSON').click();
        return { bundleLoad, render, searchMs, filterMs, selectMs, diffMs, exportMs: queued - exportStart };
      })()`)
      if (i > 0) row.samples.push(sample)
    }
    const dir = resolve('data/raw', docPair)
    const originals = await readdir(dir).catch(() => [])
    if (['old', 'new'].every(side => originals.some(name => name.startsWith(`${side}.`)))) {
      for (let i = 0; i <= measured; i++) {
        await call('Page.navigate', { url: url.href })
        await waitFor(browser, 'document.querySelector("#upload-old")')
        const { root } = await call('DOM.getDocument')
        for (const side of ['old', 'new']) {
          const { nodeId } = await call('DOM.querySelector', { nodeId: root.nodeId, selector: `#upload-${side}` })
          await call('DOM.setFileInputFiles', { nodeId, files: [resolve(dir, originals.find(name => name.startsWith(`${side}.`)))] })
        }
        await evaluate(`window.replayStart = performance.now(); Array.from(document.querySelectorAll('main button')).find(b => b.textContent.trim() === 'Phân tích').click()`)
        await waitFor(browser, 'window.render !== undefined || document.querySelector("#upload-error")', 30000)
        const result = await evaluate(`document.querySelector('#upload-error')?.textContent ?? (bundleReceived + render - replayStart)`)
        if (i > 0) row.replay.push(result)
      }
    } else row.replayReason = 'Missing original files'
    pairs.push(row)
    console.log(docPair, JSON.stringify(row))
  }
  await writeFile(output, JSON.stringify({
    date: new Date().toISOString(),
    machine: { cpu: cpus()[0].model.trim(), logical: cpus().length, ram: totalmem(), platform: platform(), os: release() },
    browser: version.product, node: process.version, viewport: [1366, 768], warmup: 1, measured, pairs,
  }, null, 2) + '\n')
} finally {
  await browser.close()
}
