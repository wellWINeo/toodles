// Run against a local build. The optional WAV is a simulated microphone.
const {chromium} = require('playwright-core')
const assert = require('node:assert/strict')
const path = require('node:path')
const {readFileSync} = require('node:fs')

async function check(url, recording) {
  const origin = new URL(url).origin
  const headers = readFileSync(path.join(__dirname, '../site/_headers'), 'utf8')
  const policy = headers.match(/Content-Security-Policy: (.+)/)[1]
  const args = recording ? [
    '--use-fake-device-for-media-stream', '--use-fake-ui-for-media-stream',
    '--use-file-for-fake-audio-capture=' + path.resolve(recording)
  ] : []
  const browser = await chromium.launch({args})
  try {
    const page = await browser.newPage({locale:'en-US'})
    const errors = []
    page.on('pageerror', e => errors.push(e.message))
    page.on('console', m => {
      if (m.type() === 'error' && !m.text().includes('/vosk/blob')) console.log(m.text().slice(0,200))
    })
    await page.context().route('**/*',async route => {
      const req = route.request()
      if (req.url().startsWith('blob:')) return route.continue()
      if (new URL(req.url()).origin !== origin || req.method() !== 'GET') {
        errors.push('Unexpected request: ' + req.url())
        return route.abort()
      }
      const response = await route.fetch()
      await route.fulfill({response, headers:{...response.headers(), 'content-security-policy':policy}})
    })
    const waitFor = async text => {
      await page.waitForFunction(t => !document.querySelector('#copy-result').disabled &&
        document.querySelector('#result').textContent.includes(t), text, {timeout:15000})
    }
    await page.goto(url)
    await waitFor('900')
    await page.click('#trace-tab')
    assert.match(await page.textContent('#trace'), /set_timer/)
    await page.click('#json-tab')
    await page.click('#examples button:last-child')
    await waitFor('no_call')
    await page.click('#examples button:first-child')
    await page.click('#replay')
    await waitFor('900')
    await page.click('#tools')
    const schemas = JSON.parse(await page.inputValue('#schemas'))
    await page.fill('#schemas','[]')
    await page.click('[type=submit]')
    await page.waitForSelector('#schema-error:visible')
    schemas[0].name='local_timer'
    await page.fill('#schemas', JSON.stringify(schemas))
    await page.click('[type=submit]')
    await waitFor('local_timer')
    await page.click('#ru')
    await page.fill('#phrase','Поставь таймер на десять минут')
    await waitFor('600')
    await page.setViewportSize({width:360,height:800})
    assert.equal(await page.evaluate(()=>document.body.scrollWidth),360)
    await page.click('#en')
    if (recording) {
      await page.click('#mic')
      await page.waitForFunction(()=>!document.querySelector('#phrase').readOnly, null, {timeout:20000})
      await waitFor('set_light')
      console.log(await page.inputValue('#phrase'), await page.textContent('#result'))
      assert.equal(JSON.parse(await page.textContent('#result')).arguments.room,'kitchen')
    }
    assert.deepEqual(errors,[])
    console.log('Site, local-only requests, schema editing and both languages passed.')
  } finally { await browser.close() }
}
check(process.argv[2] || 'http://127.0.0.1:8795/', process.argv[3]).catch(e => {
  console.error(e)
  process.exitCode = 1
})
