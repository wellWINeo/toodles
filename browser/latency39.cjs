// Warm, sequential Web Worker round-trips. Run after building the opt-in preview.
const assert = require('node:assert/strict')
const http = require('node:http')
const fs = require('node:fs/promises')
const path = require('node:path')
const {chromium} = require('playwright-core')
const panel = require('../benchmarks/validation39.json')

async function measure() {
  const server = http.createServer(async (req, res) => {
    if (req.url === '/') {
      res.writeHead(200, {'content-type':'text/html'})
      return res.end('<!doctype html><title>Local timing test</title>')
    }
    const asset = req.url.match(/^\/(site|dist\/preview39)\/(engine\.js|engine\/[\w.-]+)$/)
    if (!asset) return res.writeHead(404).end()
    try {
      const file = await fs.readFile(path.join(__dirname, '..', asset[1], asset[2]))
      const mime = {'.wasm':'application/wasm', '.js':'text/javascript'}
      res.writeHead(200, {'content-type':mime[path.extname(asset[2])] || 'application/octet-stream'})
      res.end(file)
    } catch { res.writeHead(404).end() }
  })
  const browser = await chromium.launch()
  try {
    await new Promise(resolve => server.listen(0,'127.0.0.1',resolve))
    const page = await browser.newPage()
    await page.goto('http://127.0.0.1:' + server.address().port)
    const result = await page.evaluate(async rows => {
      const engines = []
      for (const root of ['site','dist/preview39']) {
        const {createEngine} = await import('/'+root+'/engine.js')
        engines.push(await createEngine())
      }
      const series = []
      const sample = async (engine, {lang,text}) => {
        const start = performance.now()
        const {result, trace} = await engine.predict(lang, text)
        return {ms:performance.now()-start, status:result.status, retry:!!trace.first_view}
      }
      const phrases = [{lang:'en',text:'turn on light in living room'},
        {lang:'en',text:'turn off light in living room'},{lang:'en',text:'set timer for ten secs'}]
      for (const engine of engines) {
        for (const row of [...phrases,...rows]) await sample(engine,row)
      }
      for (let round=0; round<30; round++) {
        const queries = round<3 ? [...phrases,...rows] : phrases
        for (const [i,row] of queries.entries()) {
          const both = {}
          for (const j of (round+i)%2 ? [1,0] : [0,1]) {
            both[j ? 'v39':'base'] = await sample(engines[j],row)
          }
          series.push({input:i<3 ? row.text : 'panel', ...both})
        }
      }
      engines.forEach(e => e.close())
      return series
    }, panel)
    const summary = {chromium:browser.version(), measurements:{}}
    for (const key of new Set(result.map(x => x.input))) {
      const data = result.filter(x => x.input===key)
      const row = {n:data.length,retries:data.filter(x => x.v39.retry).length}
      for (const engine of ['base','v39']) {
        const sorted = data.map(x => x[engine].ms).sort((a,b) => a-b)
        const percentile = p => Number(sorted[Math.ceil(sorted.length*p)-1].toFixed(2))
        row[engine] = {p50_ms:percentile(0.5),p95_ms:percentile(0.95)}
      }
      summary.measurements[key] = row
    }
    assert.equal(summary.measurements['turn off light in living room'].retries,30)
    console.log(JSON.stringify(summary,null,2))
  } finally { await browser.close(); server.close() }
}
measure().catch(error => { console.error(error); process.exitCode = 1 })
