import { waveform } from './wave.js'

const $ = id => document.getElementById(id)
const phrase = $('phrase'), mic = $('mic'), replay = $('replay'), tools = $('tools')
const animate = waveform($('wave'))
const examples = {
  en: [['Timer','Set timer for fifteen minutes'],['Lights','Turn on the lights in the kitchen'],
       ['Weather','What is the weather in London'],['Cancel','Never mind']],
  ru: [['Таймер','Поставь таймер на пятнадцать минут'],['Свет','Включи свет на кухне'],
       ['Погода','Какая погода в Москве'],['Отмена','Отбой']]
}
const localized = [...document.querySelectorAll('[data-ru]')]
for (const el of localized) el.dataset.en = el.textContent
let lang = 'en', engine, speech, audioMode = '', recordingId = 0, playback
let revision = 0, pending, calculating = false, debounce
const menus = {}, inputs = {}
const tr = (en, ru) => lang === 'ru' ? ru : en
const icon = (btn, id) => btn.querySelector('use').setAttribute('href', '#'+id)

function status(text, state='busy') {
  $('status').textContent = text
  $('status').parentElement.dataset.state = state
}
function error(message='') {
  $('notice').hidden = !message
  $('notice').textContent = message
}
function ready() {
  if (!engine) return
  if (audioMode === 'record') status(tr('Listening…', 'Слушаю…'))
  else if (playback) status(tr('Replaying…', 'По словам…'))
  else if (!audioMode) status(tr('Running locally', 'В браузере'), 'ready')
}
function controls() {
  tools.disabled = !engine || !!audioMode || !!playback
  replay.disabled = !engine || !!audioMode || !phrase.value.trim()
  mic.disabled = !engine || !!playback || audioMode === 'finishing'
  phrase.readOnly = !!audioMode
  $('clear').disabled = !!audioMode
  mic.querySelector('span').textContent = audioMode ? tr('Stop','Стоп') : tr('Speak','Говорить')
  replay.querySelector('span').textContent = playback ? tr('Stop','Стоп') : tr('Word by word','По словам')
  icon(mic, audioMode ? 'stop' : 'microphone')
  icon(replay, playback ? 'stop' : 'play')
  animate(!!playback || audioMode === 'record')
  const count = menus[lang]?.length || 8
  $('tool-count').textContent = tr(count + (count===1?' tool':' tools'),'Схемы · '+count)
  for (const [i,button] of [...$('examples').children].entries()) {
    button.disabled = !!audioMode
    button.setAttribute('aria-pressed',phrase.value === examples[lang][i][1])
  }
}

function highlight(raw) {
  const view = $('result')
  view.replaceChildren()
  // Use text nodes even when a tool name or argument contains markup.
  const tokens = /"(?:\\.|[^"\\])*"|true|false|-?\d+/g
  let cursor = 0
  for (const m of raw.matchAll(tokens)) {
    const next = m.index + m[0].length
    const span = document.createElement('span')
    span.className = raw[next] === ':' ? 'key' : m[0].startsWith('"') ? 'str' : 'num'
    span.textContent = m[0]
    view.append(raw.slice(cursor,m.index), span)
    cursor = next
  }
  view.append(raw.slice(cursor))
}
function formatTrace({candidates, threshold, passes, reason, query}) {
  const lines = [tr('Decision','Решение')+'  '+reason]
  if (query) lines.push(tr('Query','Запрос')+'  '+query)
  if (candidates.length) {
    lines.push('',tr('Tool · independent → final','Схема · отдельно → итог'))
    for (const row of candidates)
      lines.push(row.name+'   '+Number(row.independent).toFixed(2)+' → '+row.score.toFixed(2))
    lines.push(tr('Cutoff','Порог')+'  '+threshold.toFixed(2))
  }
  if (passes.length) {
    lines.push('',tr('Decoder passes','Проходы декодера'))
    passes.forEach((value,i) => lines.push((i+1)+'  '+JSON.stringify(value)))
  }
  return lines.join('\n')
}
function blank(message) {
  $('elapsed').textContent = ''
  $('copy-result').disabled = true
  $('trace').textContent = $('result').textContent = message
}

// Coalesce revisions while a prediction is running. Never show stale results.
async function processLatest() {
  if (calculating || !engine) return
  calculating = true
  try {
    while (pending) {
      const job = pending
      pending = null
      if (job.id !== revision) continue
      try {
        const start = performance.now()
        const {result,trace} = await engine.predict(lang, job.text, menus[lang])
        if (job.id !== revision) continue
        $('elapsed').textContent = Math.round(performance.now()-start)+' ms'
        highlight(JSON.stringify(result,null,2))
        $('trace').textContent = formatTrace(trace)
        $('copy-result').disabled = false
        ready()
      } catch (e) {
        if (job.id !== revision) continue
        blank(e.message)
        status(tr('Check input','Проверьте ввод'),'error')
      }
    }
  } finally { calculating = false }
}
function update(delay=0) {
  controls()
  clearTimeout(debounce)
  const id = ++revision, text = phrase.value.trim()
  error()
  if (!engine) return
  if (!text) {
    blank(tr('Speak or type a command.','Произнесите или напишите команду.'))
    ready()
    return
  }
  $('copy-result').disabled = true
  if (delay) blank('…')
  debounce = setTimeout(() => {
    pending = {id,text}
    processLatest()
  },delay)
}
function endReplay() {
  clearInterval(playback)
  playback = null
}
replay.onclick = () => {
  if (playback) {
    endReplay()
    return update()
  }
  const words = phrase.value.trim().split(/\s+/)
  let index = 0
  function step() {
    phrase.value = words.slice(0,++index).join(' ')
    if (index >= words.length) endReplay()
    update()
  }
  playback = setInterval(step,510)
  step()
}
phrase.oninput = () => { endReplay(); update(130) }
phrase.onkeydown = event => {
  if (event.key === 'Enter' && !event.isComposing) {
    event.preventDefault()
    if (!audioMode) { endReplay(); update() }
  }
}
$('clear').onclick = () => {
  endReplay()
  phrase.value = ''
  update()
  phrase.focus()
}

function cancelMic() {
  recordingId++
  audioMode = ''
  speech?.abort()
  controls()
  ready()
}
mic.onclick = async () => {
  if (audioMode === 'record') {
    audioMode = 'finishing'
    status(tr('Finishing…','Завершаю…'))
    controls()
    speech.stop()
    return
  }
  if (audioMode) return cancelMic()
  const id = ++recordingId
  audioMode = 'load'
  controls()
  error()
  const fail = e => {
    if (recordingId !== id) return
    cancelMic()
    speech?.dispose()
    speech = null
    error(tr('Microphone unavailable. You can still type. ','Микрофон недоступен. Используйте текст. ')+e.message)
  }
  try {
    if (!speech) {
      status(tr('Loading speech model…','Загрузка Vosk…'))
      const {createSpeech} = await import('./voice/voice.js')
      if (recordingId !== id) return
      const worker = await createSpeech(lang, message => {
        if (recordingId === id) status(message)
      })
      if (recordingId !== id) return worker.dispose()
      speech = worker
    }
    status(tr('Allow microphone…','Разрешите микрофон…'))
    await speech.start((text, final) => {
      if (recordingId !== id) return
      phrase.value = text
      if (final) {
        audioMode = ''
        recordingId++
        ready()
      }
      update()
      if (final && !text) error(tr('No speech detected.','Речь не обнаружена.'))
    }, fail)
    if (recordingId !== id) return
    audioMode = 'record'
    phrase.value = ''
    update()
  } catch (e) { fail(e) }
}
function selectTab(json) {
  $('json-tab').setAttribute('aria-pressed', json)
  $('trace-tab').setAttribute('aria-pressed', !json)
  $('result').hidden = !json
  $('trace').hidden = json
  $('copy-result').setAttribute('aria-label',json?'Copy JSON':'Copy trace')
}
$('json-tab').onclick = () => selectTab(true)
$('trace-tab').onclick = () => selectTab(false)
$('copy-result').onclick = async () => {
  try {
    await navigator.clipboard.writeText($($('result').hidden?'trace':'result').textContent)
    icon($('copy-result'),'tick')
    setTimeout(() => icon($('copy-result'),'copy'),1300)
  } catch { error(tr('Select the output to copy it manually.','Выделите результат и скопируйте вручную.')) }
}

const dialog = $('catalog'), schemas = $('schemas')
tools.onclick = () => {
  schemas.value = JSON.stringify(menus[lang],null,2)
  $('schema-error').hidden = true
  dialog.showModal()
}
$('dismiss').onclick = () => dialog.close()
$('reset').onclick = async () => {
  schemas.value = JSON.stringify(await engine.tools(lang),null,2)
  $('schema-error').hidden = true
}
$('edit-tools').onsubmit = async event => {
  event.preventDefault()
  const submit = event.submitter
  submit.disabled = true
  const editing = lang
  try {
    const value = JSON.parse(schemas.value)
    await engine.predict(editing,'',value)
    if (!dialog.open || editing !== lang) return
    menus[lang] = value
    dialog.close()
    update()
  } catch (e) {
    $('schema-error').textContent = e.message
    $('schema-error').hidden = false
  } finally { submit.disabled = false }
}

function language(next) {
  if (lang !== next) {
    endReplay()
    cancelMic()
    speech?.dispose()
    speech = null
    inputs[lang] = phrase.value
  }
  lang = document.documentElement.lang = next
  for (const el of localized) el.textContent = el.dataset[lang]
  for (const code of ['ru','en']) $(code).setAttribute('aria-pressed',code===lang)
  $('examples').replaceChildren()
  for (const [label,text] of examples[lang]) {
    const button = document.createElement('button')
    button.textContent = label
    button.title = text
    button.onclick = () => {
      endReplay()
      phrase.value = text
      update()
    }
    $('examples').append(button)
  }
  phrase.placeholder = tr('Type a command…','Введите команду…')
  phrase.value = inputs[lang] ?? examples[lang][0][1]
  $('clear').setAttribute('aria-label',tr('Clear','Очистить'))
  $('dismiss').setAttribute('aria-label',tr('Close','Закрыть'))
  update()
}
for (const code of ['en','ru']) $(code).onclick = () => { if (lang !== code) language(code) }
language(navigator.language?.startsWith('ru')?'ru':'en')
blank(tr('Loading the local model…','Загружаю модель…'))
try {
  const {createEngine} = await import('./engine.js')
  const runtime = await createEngine(message => status(message))
  for (const code of ['en','ru']) menus[code] = await runtime.tools(code)
  engine = runtime
  update()
} catch (e) {
  status(tr('Load failed','Ошибка загрузки'),'error')
  blank(tr('Reload the page to retry.','Перезагрузите страницу для повтора.'))
  error(e.message)
}
window.addEventListener('pagehide', () => {
  cancelMic()
  speech?.dispose()
  speech = null
})
