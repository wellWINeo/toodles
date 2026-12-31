// Test the actual Web Worker against saved MLX outputs, including partial revisions.
const assert = require('node:assert/strict')
const {chromium} = require('playwright-core')
const panel = require('../benchmarks/validation39.json')
const reference = require('../results/exp38/validation.json')

async function check(url) {
  const browser = await chromium.launch()
  try {
    const page = await browser.newPage()
    await page.goto(url)
    await page.waitForFunction(() => !document.querySelector('#copy-result').disabled)
    await page.fill('#phrase','turn off light in living room')
    await page.waitForFunction(() => document.querySelector('#result').textContent.includes('living room'))
    await page.click('#trace-tab')
    assert.match(await page.textContent('#trace'), /Second check/)
    assert.match(await page.textContent('#trace'), /After validation/)
    const {predictions, outputs} = await page.evaluate(async rows => {
      const {createEngine} = await import('./engine.js')
      const engine = await createEngine()
      const predictions = []
      const outputs = []
      try {
        for (const text of ['turn on light in', 'turn on light in living',
          'turn on light in living room', 'turn off light in living room',
          'turn off light in living room never mind', 'set timer for ten secs',
          'set timer for 10s', 'set timer for 2 mins and 5 secs', 'set timer for -10 secs']) {
          const {result} = await engine.predict('en', text)
          predictions.push(result)
        }
        for (const {lang, text} of rows)
          outputs.push((await engine.predict(lang, text)).result)
      } finally { engine.close() }
      return {predictions, outputs}
    }, panel)
    const light = on => ({status:'call',tool:'set_light',arguments:{room:'living room',on}})
    const timer = seconds => ({status:'call',tool:'set_timer',arguments:{seconds}})
    const declined = {status:'no_call'}
    assert.ok(predictions.slice(0,2).every(p => p.status !== 'call'))
    assert.deepEqual(predictions.slice(2), [light(true),light(false),declined,timer(10),
      timer(10),timer(125),declined])
    panel.forEach(({lang, text}, i) => {
      const record = reference[lang].records.find(r => r.id === String(i))
      assert.deepEqual(outputs[i], record.outputs.v39, text)
    })
    console.log('Revisions, arguments, rejection, trace and', panel.length, 'MLX/worker comparisons passed.')
  } finally { await browser.close() }
}
check(process.argv[2] || 'http://127.0.0.1:8739/').catch(e => {
  console.error(e)
  process.exitCode = 1
})
