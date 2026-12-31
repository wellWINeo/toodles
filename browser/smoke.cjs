// Test the release artifacts, with every network request outside site/ blocked.
const assert = require('node:assert/strict')
const fs = require('node:fs/promises')
const http = require('node:http')
const path = require('node:path')
const { chromium } = require('playwright-core')
const { execFileSync } = require('node:child_process')

async function parity(page) {
  const cwd = path.join(__dirname, '..')
  const python = process.env.PYTHON || 'python3'
  const script = `
from benchmarks.novel32 import cases
import json, sys
print(json.dumps([[r['id'], r['text'], r['tools']] for r in cases(sys.argv[1])], ensure_ascii=False))
`
  for (const lang of ['en', 'ru']) {
    const inputs = JSON.parse(execFileSync(python, ['-B', '-c', script, lang], {
      cwd, maxBuffer: 8 * 1024 * 1024,
    }))
    const archive = path.join(cwd, 'results', 'exp32', lang + '-strict.json')
    const {results} = JSON.parse(await fs.readFile(archive, 'utf8'))
    const predictions = new Map(results.map(row => [row.id, row.prediction]))
    assert.equal(inputs.length, 352)
    assert.equal(predictions.size, 352)
    const observed = await page.evaluate(async ({lang, inputs}) => {
      const { createEngine } = await import('./engine.js')
      const engine = await createEngine()
      const rows = []
      for (const [id, text, menu] of inputs) {
        rows.push([id, (await engine.predict(lang, text, menu)).result])
      }
      engine.close()
      return rows
    }, {lang, inputs})
    for (const [id, result] of observed) {
      assert.deepEqual(result, predictions.get(id), lang + ' ' + id)
      predictions.delete(id)
    }
    assert.equal(predictions.size, 0)
    console.log(lang, observed.length, 'predictions matched the archived MLX outputs')
  }
}

async function test() {
  const root = path.join(__dirname, '..', 'site')
  const server = http.createServer(async (req, res) => {
    if (req.url === '/') {
      res.setHeader('content-type', 'text/html')
      return res.end('<!doctype html><meta charset="utf-8"><title>Worker test</title>')
    }
    const asset = new URL(req.url, 'http://localhost').pathname
    if (/^\/(engine\.js|engine\/[\w.-]+)$/.test(asset)) {
      try {
        const bytes = await fs.readFile(path.join(root, asset))
        const type = {'.js': 'text/javascript', '.wasm': 'application/wasm'}[path.extname(asset)]
        res.setHeader('content-type', type || 'application/octet-stream')
        return res.end(bytes)
      } catch {}
    }
    res.writeHead(404).end()
  })
  const browser = await chromium.launch()
  try {
    await new Promise(resolve => server.listen(0, '127.0.0.1', resolve))
    const page = await browser.newPage()
    const base = `http://127.0.0.1:${server.address().port}/`
    const external = []
    await page.context().route('**/*', route => {
      if (route.request().url().startsWith(base)) return route.continue()
      external.push(route.request().url())
      return route.abort()
    })
    page.on('console', message => console.log(message.text()))
    await page.goto(base)
    const result = await page.evaluate(async () => {
      const { createEngine } = await import('./engine.js')
      const engine = await createEngine(console.log)
      const en = await engine.tools('en')
      const ru = await engine.tools('ru')
      const outputs = []
      const check = async (lang, text, menu) => {
        const start = performance.now()
        const {result, trace} = await engine.predict(lang, text, menu)
        console.log(lang, text, (performance.now() - start).toFixed(0), 'ms', JSON.stringify(result))
        outputs.push({result, trace})
      }
      const timer = 'set timer for fifteen minutes'
      await check('en', timer, en)
      await check('en', timer + ' never mind', en)
      await check('en', timer, en.filter(t => t.name !== 'set_timer'))
      await check('ru', 'поставь таймер на десять минут', ru)
      await check('en', 'turn off the lights in the kitchen', en)
      await check('ru', 'установи яркость экрана на 42 процента', [{
        name: 'new_tool',
        description: 'Установить яркость экрана в процентах',
        parameters: {
          type: 'object', required: ['level'],
          properties: {level: {type: 'integer', description: 'Яркость в процентах'}},
        },
      }])
      try {
        await engine.predict('en', 'test', [])
        throw new Error('Empty catalog accepted')
      } catch (error) {
        if (!error.message.includes('Expected a list')) throw error
      }
      await check('en', timer)
      engine.close()
      return outputs
    })
    const call = (tool, args) => ({status: 'call', tool, arguments: args})
    assert.deepEqual(result.map(r => r.result), [
      call('set_timer', {seconds: 900}), {status: 'no_call'}, {status: 'no_call'},
      call('set_timer', {seconds: 600}), call('set_light', {room: 'kitchen', on: false}),
      call('new_tool', {level: 42}), call('set_timer', {seconds: 900}),
    ])
    assert.equal(result[0].trace.input, 'set timer for fifteen minutes')
    assert.equal(result[0].trace.query, 'set timer for 900 seconds')
    assert.equal(result[0].trace.candidates[0].name, 'set_timer')
    assert.equal(result[0].trace.passes.length, 4)
    if (process.argv.includes('--parity')) await parity(page)
    assert.deepEqual(external, [])
    console.log('Compact 32 browser smoke test passed')
  } finally {
    await browser.close()
    server.close()
  }
}

test().catch(error => {
  console.error(error)
  process.exitCode = 1
})
