// Run against a local build. Optional EN and RU WAVs play at the live cue.
const {chromium} = require('playwright-core')
const assert = require('node:assert/strict')
const path = require('node:path')
const {readFileSync} = require('node:fs')

async function checkMicrophone(page, waitFor, english, russian) {
  // Hold the model request independently of permission. A simulated Web Audio
  // input avoids a physical mic and lets playback wait for slow cold starts.
  await page.evaluate(() => {
    const test = window.testMic = {requests:0}
    const gate = new Promise(resolve => { test.release = resolve })
    const fetch = window.fetch
    window.fetch = async (...args) => {
      if (String(args[0]).endsWith('/voice/models.json')) {
        test.loading = true
        await gate
      }
      return fetch(...args)
    }
    navigator.mediaDevices.getUserMedia = () => new Promise((resolve,reject) => {
      test.requests++
      test.deny = () => reject(new DOMException('Denied','NotAllowedError'))
      test.grant = () => {
        test.context ??= new AudioContext()
        test.input = test.context.createMediaStreamDestination()
        test.track = test.input.stream.getAudioTracks()[0]
        resolve(test.input.stream)
      }
    })
  })
  const mic = page.locator('#mic')
  const cue = page.locator('#mic-cue')
  const ended = () => page.waitForFunction(() => window.testMic.track.readyState === 'ended')
  assert.equal(await mic.textContent(),'Start')
  await mic.click()
  await page.waitForFunction(() => window.testMic.loading && window.testMic.requests === 1)
  assert.equal(await mic.textContent(),'Cancel')
  assert.match(await cue.textContent(),/Allow microphone/)
  await page.evaluate(() => window.testMic.deny())
  await page.waitForSelector('#notice:visible')
  assert.match(await page.textContent('#notice'),/site settings/)
  assert.equal(await mic.textContent(),'Start')

  await mic.click()
  await mic.click()
  await page.evaluate(() => window.testMic.grant())
  await ended() // A late permission grant after cancellation must not record.
  await mic.click()
  await page.evaluate(() => window.testMic.grant())
  assert.equal(await page.evaluate(() => window.testMic.track.enabled),false)
  assert.match(await cue.textContent(),/Getting ready/)
  await page.click('#ru')
  await ended()
  assert.equal(await mic.textContent(),'Начать')
  await page.evaluate(() => window.testMic.release())

  for (const [lang, wav] of [['en', english], ['ru', russian]]) {
    if (lang === 'ru' && !wav) continue
    await page.click('#'+lang)
    await mic.click()
    await page.evaluate(() => window.testMic.grant())
    await page.waitForSelector('#mic-cue[data-mode="record"]', {timeout:60000})
    assert.equal(await cue.textContent(),lang === 'en' ? 'Speak now' : 'Говорите')
    assert.equal(await page.evaluate(() => window.testMic.track.enabled),true)
    assert.equal(await page.evaluate(()=>document.body.scrollWidth),360)
    if (wav) {
      await page.evaluate(async data => {
        const {context,input} = window.testMic
        await context.resume()
        const source = context.createBufferSource()
        source.buffer = await context.decodeAudioData(Uint8Array.from(atob(data), c => c.charCodeAt(0)).buffer)
        source.connect(input)
        source.start()
      }, readFileSync(wav).toString('base64'))
    } else await mic.click()
    await ended()
    await page.waitForFunction(() => !document.querySelector('#phrase').readOnly)
    if (wav) {
      console.log(lang, await page.inputValue('#phrase'), await page.textContent('#notice'))
      await waitFor(lang === 'en' ? 'set_light' : '600')
      const {arguments:args} = JSON.parse(await page.textContent('#result'))
      if (lang === 'en') assert.equal(args.room,'kitchen')
      else assert.equal(args.seconds,600)
      console.log(args)
    }
  }
  await mic.click()
  await page.evaluate(() => window.testMic.grant())
  await page.waitForSelector('#mic-cue[data-mode="record"]')
  await page.evaluate(() => window.dispatchEvent(new Event('pagehide')))
  await ended()
  await page.evaluate(() => window.testMic.context.close())
  console.log('Permission, retry, cancellation, language switch, readiness and release passed.')
}

async function check(url, english, russian) {
  const origin = new URL(url).origin
  const headers = readFileSync(path.join(__dirname, '../site/_headers'), 'utf8')
  const policy = headers.match(/Content-Security-Policy: (.+)/)[1]
  const browser = await chromium.launch()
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
    for (const [command, on] of [['turn on light in living room',true],['turn off light in living room',false]]) {
      await page.fill('#phrase',command)
      await waitFor('living room')
      assert.deepEqual(JSON.parse(await page.textContent('#result')),
        {status:'call', tool:'set_light', arguments:{room:'living room',on}})
    }
    assert.match(await page.textContent('#trace'), /Second check/)
    for (const command of ['turn off light and living room','turn off light in living room never mind',
      'set timer for -10 secs','put -10 seconds on a timer']) {
      await page.fill('#phrase',command)
      await waitFor('no_call')
    }
    for (const [command,seconds] of [['set timer for ten secs',10],['set timer for 10s',10],
      ['set timer for 2 mins and 5 secs',125],['put 90 seconds on a timer',90]]) {
      await page.fill('#phrase',command)
      await waitFor('set_timer')
      assert.deepEqual(JSON.parse(await page.textContent('#result')),
        {status:'call',tool:'set_timer',arguments:{seconds}})
    }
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
    const delay = structuredClone(schemas)
    delay[0].name='timer_delay'
    delay[0].description='Delay a timer'
    await page.fill('#schemas', JSON.stringify(delay))
    await page.click('[type=submit]')
    await page.fill('#phrase','set timer for ten secs')
    await waitFor('no_call')
    await page.click('#tools')
    schemas[0].name='local_timer'
    await page.fill('#schemas', JSON.stringify(schemas))
    await page.click('[type=submit]')
    await waitFor('local_timer')
    await page.click('#ru')
    await page.fill('#phrase','Выключи пожалуйста свет в зимнем саду')
    await waitFor('зимнем саду')
    assert.deepEqual(JSON.parse(await page.textContent('#result')),
      {status:'call',tool:'set_light',arguments:{room:'зимнем саду',on:false}})
    await page.fill('#phrase','Поставь таймер на 12 сек')
    await waitFor('12')
    await page.fill('#phrase','Поставь таймер на десять минут')
    await waitFor('600')
    await page.setViewportSize({width:360,height:800})
    assert.equal(await page.evaluate(()=>document.body.scrollWidth),360)
    await page.click('#en')
    await checkMicrophone(page, waitFor, english, russian)
    assert.deepEqual(errors,[])
    console.log('Site, local-only requests, schema editing and both languages passed.')
  } finally { await browser.close() }
}
check(process.argv[2] || 'http://127.0.0.1:8795/', process.argv[3], process.argv[4]).catch(e => {
  console.error(e)
  process.exitCode = 1
})
