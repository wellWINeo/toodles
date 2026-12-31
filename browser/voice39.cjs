// Optional macOS speech smoke test. Inject generated WAVs into a virtual mic.
// The browser never has access to a physical microphone.
const {execFileSync} = require('node:child_process')
const fs = require('node:fs')
const {chromium} = require('playwright-core')
const samples = {
  en: ['Turn on light in living room', 'Turn off light in living room',
       'Set timer for ten seconds', 'Turn off light in living room never mind'],
  ru: ['Включи свет в гостиной', 'Выключи свет в гостиной',
       'Поставь таймер на десять секунд', 'Выключи свет в гостиной хотя нет отбой']
}

async function test() {
  const folder = '.local/exp38'
  fs.mkdirSync(folder, {recursive:true})
  const browser = await chromium.launch()
  try {
    const page = await browser.newPage()
    await page.addInitScript(() => {
      navigator.mediaDevices.getUserMedia = async () => {
        window.ctx ??= new AudioContext()
        window.sourceMic = ctx.createMediaStreamDestination()
        return sourceMic.stream
      }
    })
    await page.goto(process.argv[2] || 'http://127.0.0.1:8739/')
    for (const [lang, texts] of Object.entries(samples)) {
      await page.click('#' + lang)
      for (const [i, text] of texts.entries()) {
        const path = folder + '/' + lang + i + '.wav'
        const voice = lang === 'en' ? 'Samantha' : 'Milena'
        execFileSync('/usr/bin/say', ['-v',voice,'-r','158','-o',path,'--data-format=LEI16@16000',text])
        await page.click('#mic')
        await page.waitForSelector('#mic-cue[data-mode="record"]', {timeout:60000})
        await page.evaluate(async data => {
          await ctx.resume()
          const source = ctx.createBufferSource()
          source.buffer = await ctx.decodeAudioData(Uint8Array.from(atob(data), c => c.charCodeAt(0)).buffer)
          source.connect(sourceMic)
          window.drafts = []
          window.watch = new MutationObserver(() => {
            const field = document.querySelector('#phrase')
            const payload = document.querySelector('#result').textContent
            if (field.readOnly && payload.startsWith('{'))
              drafts.push({text:field.value, prediction:JSON.parse(payload)})
          })
          watch.observe(document.querySelector('#result'), {childList:true})
          source.start()
        }, fs.readFileSync(path).toString('base64'))
        await page.waitForFunction(() => !document.querySelector('#phrase').readOnly &&
          (!document.querySelector('#copy-result').disabled || !document.querySelector('#notice').hidden))
        const data = await page.evaluate(() => {
          watch.disconnect()
          const payload = document.querySelector('#result').textContent
          return {drafts, transcript:document.querySelector('#phrase').value,
            final:payload.startsWith('{') ? JSON.parse(payload) : null}
        })
        console.log(JSON.stringify({lang,voice,text,...data}))
      }
    }
  } finally { await browser.close() }
}
test().catch(error => { console.error(error); process.exitCode = 1 })
