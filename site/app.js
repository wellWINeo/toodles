import { waveform } from './wave.js'
import { createSpeech, requestMicrophone } from './voice/voice.js'

const $ = id => document.getElementById(id)
const phrase = $('phrase'), mic = $('mic'), replay = $('replay'), tools = $('tools')
const animate = waveform($('wave'))
const examples = {
  en: [['Timer','Set timer for fifteen minutes'],['Lights','Turn off light in living room'],
       ['Weather','What is the weather in London'],['Cancel','Never mind']],
  ru: [['Таймер','Поставь таймер на пятнадцать минут'],['Свет','Включи свет на кухне'],
       ['Погода','Какая погода в Москве'],['Отмена','Отбой']]
}
const localized = [...document.querySelectorAll('[data-ru]')]
for (const el of localized) el.dataset.en = el.textContent
let lang = 'en', engine, speech, audioMode = '', micRequest, playback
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
  if (audioMode === 'record') status(tr('Listening…', 'Слушаю…'), 'record')
  else if (playback) status(tr('Replaying…', 'По словам…'))
  else if (!audioMode) status(tr('Running locally', 'В браузере'), 'ready')
}
function controls() {
  tools.disabled = !engine || !!audioMode || !!playback
  replay.disabled = !engine || !!audioMode || !phrase.value.trim()
  replay.hidden = !!audioMode
  mic.disabled = !engine || !!playback || audioMode === 'finishing'
  phrase.readOnly = !!audioMode
  phrase.placeholder = audioMode === 'record' ? tr('Listening…','Слушаю…') :
    tr('Type a command…','Введите команду…')
  $('clear').disabled = !!audioMode
  const setup = audioMode === 'permission' || audioMode === 'prepare'
  mic.querySelector('span').textContent = setup ? tr('Cancel','Отмена') :
    audioMode ? tr('Stop','Стоп') : tr('Start','Начать')
  const cue = $('mic-cue')
  if (cue.dataset.mode !== audioMode) {
    cue.dataset.mode = audioMode
    cue.textContent = ({
      permission: tr('Allow microphone access','Разрешите доступ к микрофону'),
      prepare: tr('Getting ready…','Подготовка…'),
      record: tr('Speak now','Говорите'),
      finishing: tr('Finishing…','Завершаю…')
    })[audioMode] || ''
  }
  replay.querySelector('span').textContent = playback ? tr('Stop','Стоп') : tr('Word by word','По словам')
  icon(mic, setup ? 'close' : audioMode ? 'stop' : 'microphone')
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
function formatTrace({candidates, threshold, passes, reason, query, first_view, resolved, transcript, normalized}) {
  const lines = [tr('Decision','Решение')+'  '+reason]
  if (normalized) lines.push(tr('Input','Ввод')+'  '+transcript, tr('Normalized','После нормализации')+'  '+normalized)
  if (first_view) {
    const top = first_view.candidates[0]
    lines.push(tr('Original query','Исходный запрос')+'  '+first_view.query,
      top.name+'   '+top.score.toFixed(2)+' < '+first_view.threshold.toFixed(2),
      '',tr('Second check','Повторная проверка'))
  }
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
  if (resolved) lines.push('',tr('After validation','После проверки'),JSON.stringify(resolved))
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
        const {result,trace} = await engine.predict(lang, job.text, menus[lang], job.speech)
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
function update(delay=0, speech=false) {
  controls()
  clearTimeout(debounce)
  const id = ++revision, text = phrase.value.trim()
  error()
  if (!engine) return
  if (!text) {
    blank(audioMode === 'record' ? tr('Waiting for speech…','Ожидаю речь…') :
      tr('Speak or type a command.','Произнесите или напишите команду.'))
    ready()
    return
  }
  $('copy-result').disabled = true
  if (delay) blank('…')
  debounce = setTimeout(() => {
    pending = {id,text,speech}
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
  micRequest?.abort()
  micRequest = null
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
  micRequest = new AbortController()
  const {signal} = micRequest
  audioMode = 'permission'
  const waiting = tr('Waiting for permission…','Ожидаю разрешения…')
  status(waiting)
  controls()
  error()
  const fail = e => {
    if (signal.aborted) return
    cancelMic()
    speech?.dispose()
    speech = null
    if (e.name === 'NotAllowedError') {
      error(tr('Allow microphone access in the site settings and press Start again.',
        'Разрешите доступ к микрофону в настройках сайта и снова нажмите «Начать».'))
    } else {
      error(tr('Voice unavailable. You can still type. ','Голосовой ввод недоступен. Используйте текст. ')+e.message)
    }
  }
  try {
    // Both tasks start on the click. Either can finish first, or be cancelled.
    const microphone = requestMicrophone(signal).then(stream => {
      if (!signal.aborted) {
        audioMode = 'prepare'
        controls()
      }
      return stream
    })
    const recognizer = speech || createSpeech(lang, message => {
      if (!signal.aborted) status(message)
    }, signal).then(worker => {
      if (signal.aborted) return worker.dispose()
      speech = worker
      if (audioMode === 'permission') status(waiting)
    })
    const [stream] = await Promise.all([microphone, recognizer])
    if (signal.aborted) return
    status(tr('Starting microphone…','Запускаю микрофон…'))
    await speech.start((text, final) => {
      if (signal.aborted) return
      phrase.value = text
      if (final) {
        audioMode = ''
        micRequest = null
        ready()
      }
      update(0,true)
      if (final && !text) error(tr('No speech detected.','Речь не обнаружена.'))
    }, fail, stream)
    if (signal.aborted) return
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
document.addEventListener('visibilitychange', () => {
  if (document.hidden && audioMode) cancelMic()
})
