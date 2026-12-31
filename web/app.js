"use strict";

const $ = id => document.getElementById(id);
const sessionTools = new Map(), defaults = new Map();
const suggestions = { ru: "Поставь таймер на пять минут", en: "Set a timer for five minutes" };
const references = { ru: "Сбер, поставь таймер на десять минут", en: "Light up the lights in the kitchen" };
let lang = "ru", loading = false, current = null, historyRows = [], cursor = -1;
let recording = null, lastMode = "", lastSource = "";
let rendered = "", copyTimer, typingTimer;
const motion = matchMedia("(prefers-reduced-motion: reduce)");

function showNotice(message = "", retry = false) {
  $("noticeText").textContent = message;
  $("notice").hidden = !message;
  $("retry").hidden = !retry;
}

function statusLine(label, hint = "") {
  $("status").textContent = label;
  $("hint").textContent = hint;
}

function refreshControls() {
  const count = sessionTools.get(lang)?.length;
  $("toolCount").textContent = count ?? "…";
  for (const id of ["ru", "en"]) {
    $(id).disabled = loading || !!current;
    $(id).setAttribute("aria-pressed", String(id === lang));
  }
  for (const id of ["sample", "keyboard", "settings"]) {
    $(id).disabled = loading || !count || !!current;
  }
  $("mic").disabled = loading || !count;
  $("enModel").hidden = lang !== "en";
  $("ruModel").hidden = lang !== "ru";
  $("enModel").disabled = !!current || loading;
  $("repeat").hidden = !recording || !!current || loading;
  $("micLabel").textContent = current ? (current.mode === "audio" && current.ready && !current.ended
    ? "Завершить запись" : "Отменить") : "Начать запись";
  $("micIcon").setAttribute("href", current ? "#i-stop" : "#i-mic");
  $("studio").classList.toggle("running", !!current);
}

function textMode(on) {
  clearTimeout(typingTimer);
  $("actions").hidden = on;
  $("textForm").hidden = !on;
  if (on) {
    statusLine("Ввод текста", "Разбор обновляется при вводе. Нажмите Enter для итога. До 24 слов.");
    $("text").focus();
  } else {
    statusLine("Готов к записи", "Запись завершится после паузы в речи");
  }
}

function showJSON(value) {
  rendered = value ? JSON.stringify(value, null, 2) : "";
  $("copy").disabled = !value;
  $("copyIcon").setAttribute("href", "#i-copy");
  $("json").classList.toggle("empty", !value);
  $("json").textContent = value ? "" : "Здесь появится предложение модели";
  if (!value) return;
  // Highlight JSON tokens as text, including any user-defined names.
  let start = 0;
  for (const m of rendered.matchAll(/"(?:\\.|[^"\\])*"|-?\d+(?:\.\d+)?|true|false|null/g)) {
    $("json").append(rendered.slice(start, m.index));
    start = m.index + m[0].length;
    const span = document.createElement("span");
    span.textContent = m[0];
    span.className = rendered[start] === ":" ? "key" : m[0][0] === '"' ? "string" : "scalar";
    $("json").append(span);
  }
  $("json").append(rendered.slice(start));
}

const number = (value, digits = 2) => value.toLocaleString("ru-RU", {
  minimumFractionDigits: digits, maximumFractionDigits: digits
});

function item(tag, value, cls) {
  const node = document.createElement(tag);
  node.textContent = value;
  if (cls) node.className = cls;
  return node;
}

function ranking(row) {
  const trace = row?.trace;
  $("candidates").replaceChildren();
  $("cutoff").hidden = trace?.threshold == null;
  if (!$("cutoff").hidden) $("cutoff").textContent = "Порог " + number(trace.threshold);
  for (const candidate of trace?.candidates ?? []) {
    const active = candidate.name === row.prediction.tool;
    const line = item("div", "", active ? "candidate selected" : "candidate");
    line.append(item("code", candidate.name), item("span", number(candidate.score)));
    $("candidates").append(line);
  }
  const messages = {
    empty: "Нет распознанных слов",
    filtered: "После проверки отмены и отрицания команды не осталось",
    guard: "Поиск по примерам исключил все функции",
    threshold: "Лучший балл ниже порога",
    prefix: "Предварительный выбор по началу фразы. Жду аргументы.",
    sequence: "В этой версии можно предложить только одно действие.",
    selected: "Лучший балл достиг порога"
  };
  $("why").textContent = messages[trace?.reason] ??
    (row?.prediction ? "" : row ? (current ? "Сравниваю с каталогом…" : "Версия сменилась до ответа модели")
      : "Здесь появятся три лучших совпадения и их баллы");
  if (trace?.query && trace.query !== row.transcript.toLowerCase().trim()) {
    $("why").append(item("div", "Поиск по фразе «" + trace.query + "»"));
  }
}

function showPasses(row) {
  const trace = row?.trace;
  const prediction = row?.prediction;
  const fields = sessionTools.get(lang)?.find(t => t.name === prediction?.tool)?.parameters.required || [];
  $("inspection").hidden = !trace?.passes.length || !fields.length;
  if ($("inspection").hidden) return;
  $("fieldTool").textContent = prediction.tool;
  $("passes").replaceChildren();
  for (const key of fields) {
    const tr = item("tr", "");
    tr.append(item("th", key));
    const values = [...trace.passes, prediction.arguments].map(args =>
      Object.hasOwn(args, key) ? JSON.stringify(args[key]) : "—");
    values.forEach((value, i) => tr.append(item("td", value,
      i && value !== values[i - 1] ? "changed" : "")));
    $("passes").append(tr);
  }
}

function summary(row) {
  const value = row.prediction;
  if (!value) return current && row.revision === historyRows.length - 1 ? "Разбор…" : "Версия сменилась";
  if (!value.tool) return "Без вызова";
  const args = Object.entries(value.arguments).map(([k, v]) => k + "=" + JSON.stringify(v));
  if (value.status === "incomplete") args.push("…");
  return value.tool + "(" + args.join(", ") + ")";
}

function showLog() {
  $("log").hidden = !historyRows.length;
  if ($("log").hidden) {
    $("steps").replaceChildren();
    return;
  }
  $("source").textContent = lastSource;
  const finalAt = historyRows.at(-1)?.finalAt;
  const finishTime = finalAt == null ? "" : "Итог получен через " + number(finalAt) + " с. ";
  $("stepsHint").textContent = current ? "Время с начала обработки. Данные обновляются по мере распознавания."
    : finishTime + "Строки отмечены временем появления текста. Выберите версию, чтобы посмотреть её разбор.";
  for (const [i, row] of historyRows.entries()) {
    let button = $("steps").children[i];
    if (!button) {
      button = item("button", "", "step");
      button.append(item("span", number(row.elapsed) + " с", "time"), item("span", row.transcript || "—"),
                    item("code", ""), item("span", "", "badge"));
      button.onclick = () => showRevision(i);
      $("steps").append(button);
    }
    button.disabled = !!current;
    button.setAttribute("aria-pressed", String(i === cursor));
    button.children[2].textContent = summary(row);
    button.children[3].textContent = row.final ? "Итог" : "№ " + (i + 1);
    button.children[3].classList.toggle("final", !!row.final);
  }
  if (current || cursor === historyRows.length - 1) $("steps").scrollTop = $("steps").scrollHeight;
}

function showRevision(index) {
  cursor = index;
  const row = historyRows[index];
  showLog();
  ranking(row);
  showPasses(row);
  $("phase").hidden = !row;
  $("phase").className = "badge";
  $("timeline").hidden = !row;
  $("meta").hidden = !row?.prediction;
  $("transcript").classList.toggle("empty", !row?.transcript);
  $("transcript").classList.toggle("pending", !!current && !row?.final);
  $("transcript").textContent = row?.transcript || (row ? "Нет распознанных слов" :
    current ? "Жду первые слова…" : "Здесь появится текст команды");
  $("edits").hidden = !!current || !row?.transcript;
  $("reference").hidden = !lastSource;
  $("reference").textContent = lastSource + (lastMode === "sample" ? " · В записи звучит «" + references[lang] + "»" : "");
  showJSON(row?.prediction);
  if (!row) return;
  $("phase").textContent = row.final ? "Итог" : "Черновик";
  $("phase").classList.add(row.final ? "final" : "draft");
  $("version").textContent = "Версия " + (index + 1) + " из " + historyRows.length;
  $("previous").disabled = !!current || index === 0;
  $("next").disabled = !!current || index === historyRows.length - 1;
  if (!row.prediction) {
    $("json").textContent = current ? "Идёт разбор…" : "Нет ответа для этой версии";
    return;
  }
  $("decision").textContent = {
    call: "Вызов предложен", incomplete: "Не все параметры найдены", no_call: "Без вызова"
  }[row.prediction.status];
  $("ms").textContent = number(row.ms, 1) + " мс";
  $("ms").title = "Время разбора этой версии без распознавания речи";
}

function clearResult() {
  historyRows = [];
  lastMode = lastSource = "";
  $("timer").textContent = "00:00.0";
  showRevision(-1);
}

async function selectLanguage(next) {
  if (current || loading) return;
  lang = next;
  loading = true;
  showNotice();
  textMode(false);
  $("text").value = "";
  $("text").placeholder = suggestions[lang];
  recording = null;
  clearResult();
  refreshControls();
  statusLine("Загрузка каталога…");
  try {
    if (!defaults.has(lang)) {
      const response = await fetch("/api/catalog?lang=" + lang);
      if (!response.ok) throw new Error("HTTP " + response.status);
      const version = response.headers.get("X-Toodles-Model")?.match(/^compact(11|12|12\.1)$/);
      if (version) $("modelLabel").textContent = "Compact " + version[1] + " · локально";
      if (lang === "en") $("enModel").value = response.headers.get("X-Default-STT") || "kroko";
      const data = await response.json();
      validate(data);
      defaults.set(lang, data);
      sessionTools.set(lang, data);
    }
    textMode(false);
  } catch (e) {
    showNotice("Не удалось загрузить каталог. " + e.message, true);
    statusLine("Каталог недоступен");
  } finally {
    loading = false;
    refreshControls();
  }
}

function validate(list) {
  const object = x => x && typeof x === "object" && !Array.isArray(x);
  const nonempty = s => typeof s === "string" && s.trim();
  const only = (item, keys) => object(item) && Object.keys(item).every(k => keys.includes(k));
  if (!Array.isArray(list) || !list.length || list.length > 32) {
    throw new Error("Укажите массив из 1–32 функций.");
  }
  const names = new Set();
  for (const [i, t] of list.entries()) {
    if (!only(t, ["name", "description", "parameters"]) || !nonempty(t.name) || names.has(t.name) || !nonempty(t.description)) {
      throw new Error("Функция №" + (i + 1) + ". Нужны уникальное имя name, описание description и параметры parameters.");
    }
    names.add(t.name);
    const p = t.parameters;
    if (!only(p, ["type", "properties", "required", "additionalProperties"]) || p.type !== "object"
      || !object(p.properties) || !Array.isArray(p.required)
      || ("additionalProperties" in p && p.additionalProperties !== false)) {
      throw new Error(t.name + ". Задайте объект parameters со свойствами properties и списком required.");
    }
    const keys = Object.keys(p.properties);
    if (keys.length > 3 || keys.length !== p.required.length || !keys.every(k => p.required.includes(k))) {
      throw new Error(t.name + ". В required перечислите каждый из параметров ровно один раз. Допустимо до трёх параметров.");
    }
    for (const [key, spec] of Object.entries(p.properties)) {
      if (!nonempty(key) || !only(spec, ["type", "description"]) || !nonempty(spec.description)
        || !["string", "boolean", "integer"].includes(spec.type)) {
        throw new Error(t.name + "." + key + ". Нужны скалярный type и непустое описание description без ограничений.");
      }
    }
  }
}

function editCatalog(list) {
  $("invalid").hidden = true;
  $("editor").value = JSON.stringify(list, null, 2);
  $("editor").scrollTop = 0;
}

$("settings").onclick = () => {
  $("catalogLang").textContent = lang.toUpperCase();
  editCatalog(sessionTools.get(lang));
  $("dialog").showModal();
};
$("close").onclick = () => $("dialog").close();
$("reset").onclick = () => editCatalog(defaults.get(lang));
$("apply").onclick = () => {
  try {
    const data = JSON.parse($("editor").value);
    validate(data);
    const original = defaults.get(lang);
    sessionTools.set(lang, JSON.stringify(data) === JSON.stringify(original) ? original : data);
    $("dialog").close();
    showNotice();
    clearResult();
    refreshControls();
  } catch (e) {
    $("invalid").textContent = e instanceof SyntaxError ? "Ошибка JSON. " + e.message : e.message;
    $("invalid").hidden = false;
  }
};

$("copy").onclick = async () => {
  const value = rendered;
  try {
    await navigator.clipboard.writeText(value);
    if (value !== rendered) return;
    $("copyIcon").setAttribute("href", "#i-check");
    clearTimeout(copyTimer);
    copyTimer = setTimeout(() => $("copyIcon").setAttribute("href", "#i-copy"), 1800);
  } catch {
    showNotice("Не удалось скопировать JSON. Выделите текст и скопируйте вручную.");
  }
};
$("previous").onclick = () => showRevision(cursor - 1);
$("next").onclick = () => showRevision(cursor + 1);
$("ru").onclick = () => lang !== "ru" && selectLanguage("ru");
$("en").onclick = () => lang !== "en" && selectLanguage("en");
$("retry").onclick = () => selectLanguage(lang);
$("dismiss").onclick = () => showNotice();
$("keyboard").onclick = () => textMode(true);
$("correct").onclick = () => {
  $("text").value = historyRows[cursor].transcript;
  textMode(true);
};
$("byWord").onclick = () => start("text", historyRows[cursor].transcript);
$("back").onclick = () => {
  if (current?.mode === "typing") finish(current, "Отменено");
  textMode(false);
  showNotice();
  $("keyboard").focus();
};
$("text").onkeydown = event => {
  if (event.key === "Escape") $("back").click();
};

function sendTyped(s) {
  if (!s.ready || s.ended || s !== current) return;
  if (s.sent !== s.text) {
    // Leave room for the final edit within the server's 48-revision cap.
    if (s.edits >= 47 && !s.submit) {
      statusLine("Достигнут предел черновиков", "Нажмите Enter для разбора последней версии");
      return;
    }
    if (!send(s, {type: "text", text: s.text})) return;
    s.sent = s.text;
    s.edits++;
  }
  if (s.submit) end(s);
}

function updateTyped(submit) {
  clearTimeout(typingTimer);
  if ($("textForm").hidden) return;
  const text = $("text").value.trim();
  const count = text.toLowerCase().match(/[а-яёa-z0-9]+/g)?.length || 0;
  if (!count || count > 24) {
    if (current?.mode === "typing") {
      finish(current, "Ввод текста");
      clearResult();
    }
    showNotice(!text && !submit ? "" : "Введите команду длиной от 1 до 24 слов.");
    return;
  }
  if (!current) start("typing", text);
  if (current?.mode !== "typing") return;
  const s = current;
  s.text = text;
  s.submit = submit;
  if (submit) textMode(false);
  sendTyped(s);
}

$("text").oninput = () => {
  clearTimeout(typingTimer);
  typingTimer = setTimeout(() => updateTyped(false), 220);
};
$("textForm").onsubmit = e => {
  e.preventDefault();
  updateTyped(true);
};
$("sample").onclick = () => start("sample");
$("rerun").onclick = () => recording && start("replay");
$("forget").onclick = () => {
  recording = null;
  $("recordInfo").replaceChildren();
  refreshControls();
};
$("enModel").onchange = () => {
  if (recording) statusLine("Распознаватель изменён", "Повторите последнюю запись для сравнения");
  else statusLine("Готов к записи", "Выбранный распознаватель будет применён к следующей записи");
};
$("mic").onclick = () => {
  if (!current) start("audio");
  else if (current.mode === "audio" && current.ready && !current.ended) end(current);
  else finish(current, "Отменено");
};

function release(s) {
  if (s.node) s.node.port.onmessage = null;
  s.source?.disconnect();
  s.node?.disconnect();
  s.stream?.getTracks().forEach(track => track.stop());
  if (s.context?.state && s.context.state !== "closed") s.context.close().catch(() => {});
  s.node = s.source = s.stream = s.context = null;
}

function finish(s, message, error = "") {
  if (s !== current) return;
  current = null;
  clearTimeout(s.deadline);
  clearTimeout(s.tick);
  clearInterval(s.clock);
  release(s);
  s.socket?.close();
  statusLine(message, error ? "Можно попробовать ещё раз" : "Запись завершится после паузы в речи");
  showNotice(error);
  showRevision(cursor);
  refreshControls();
}

function fail(s, message) {
  finish(s, "Не удалось завершить", message);
}

function watchdog(s, timeout = 30000) {
  clearTimeout(s.deadline);
  if (s.mode === "typing" && s.ready && !s.submit) {
    // Release the single stream during long pauses. Further typing reopens
    // it with the complete current text, without producing a spurious final.
    s.deadline = setTimeout(() => {
      finish(s, "Пауза в наборе");
      statusLine("Пауза в наборе", "Продолжите ввод или нажмите Enter для итога");
    }, 25000);
    return;
  }
  s.deadline = setTimeout(() => fail(s, "Нет ответа от локального сервера. Проверьте подключение."), timeout);
}

function send(s, payload) {
  if (s !== current) return false;
  if (s.socket?.readyState !== WebSocket.OPEN || s.socket.bufferedAmount > 160000) {
    fail(s, "Соединение прервано или сервер не успевает обработать данные.");
    return false;
  }
  s.socket.send(payload instanceof ArrayBuffer ? payload : JSON.stringify(payload));
  return true;
}

function end(s) {
  if (current !== s || s.ended) return;
  s.ended = true;
  if (s.chunks?.length) {
    recording = {chunks: s.chunks, results: new Map()};
    $("recordInfo").textContent = "Последняя запись в памяти вкладки · " + number(s.chunks.length * .05) + " с";
  }
  release(s);
  clearInterval(s.clock);
  if (!send(s, {type: "end"})) return;
  watchdog(s);
  refreshControls();
  statusLine("Завершаю разбор…", "Ожидаю итоговую версию");
}

function onAudio(s, {pcm, rms}) {
  if (s !== current || s.ended || !send(s, pcm)) return;
  s.chunks?.push(pcm);
  // 50 ms windows. Require a short run of speech before tracking silence.
  s.frames++;
  s.level = Math.min(1, rms * 14);
  // Keep the normal gate for louder microphones. A lower quantile of
  // recent levels also recovers quiet speech without triggering on a
  // constant low hum. Do not normalize the PCM sent to the recognizer.
  s.levels ??= [];
  s.levels.push(rms);
  if (s.levels.length > 30) s.levels.shift();
  const sorted = [...s.levels].sort((a, b) => a - b);
  const floor = sorted[Math.floor(sorted.length * .10)];
  const gate = Math.max(.0005, Math.min(.012, 2.8 * floor));
  const voiced = rms > gate;
  s.voice = voiced ? s.voice + 1 : 0;
  if (s.voice >= 2) s.heard = true;
  s.quiet = voiced ? 0 : s.quiet + 1;
  if (s.heard && s.quiet >= 18) end(s);
  else if (!s.heard && s.frames >= 240) fail(s, "Не слышу речи. Проверьте микрофон и повторите команду.");
  else if (s.frames >= 400) end(s);
}

async function microphone(s) {
  if (!navigator.mediaDevices?.getUserMedia || !window.AudioContext || !window.AudioWorkletNode) {
    throw new Error("Микрофон недоступен. Откройте демо на localhost или по HTTPS в современном браузере.");
  }
  const context = s.context = new AudioContext();
  await context.resume();
  if (s !== current) return;
  const stream = await navigator.mediaDevices.getUserMedia({
    audio: {channelCount: 1, echoCancellation: true, noiseSuppression: true}, video: false
  });
  if (s !== current) {
    stream.getTracks().forEach(t => t.stop());
    return;
  }
  s.stream = stream;
  stream.getAudioTracks()[0].onended = () => {
    if (s === current && !s.ended) fail(s, "Микрофон отключён.");
  };
  await context.audioWorklet.addModule("/recorder.js");
  if (s !== current) return;
  s.source = context.createMediaStreamSource(stream);
  s.node = new AudioWorkletNode(context, "pcm-recorder");
  s.node.port.onmessage = e => onAudio(s, e.data);
  s.node.onprocessorerror = () => fail(s, "Ошибка обработки сигнала микрофона.");
}

function replay(s, chunks) {
  let i = 0;
  function nextBlock() {
    if (s !== current) return;
    if (i === chunks.length) return end(s);
    if (send(s, chunks[i++])) {
      s.tick = setTimeout(nextBlock, Math.max(0, i * 50 - (performance.now() - s.started)));
    }
  }
  nextBlock();
}

function ready(s) {
  if (s.ready) return;
  s.ready = true;
  s.started = performance.now();
  s.clock = setInterval(() => {
    const elapsed = Math.floor((performance.now() - s.started) / 100);
    const two = n => String(n).padStart(2, "0");
    $("timer").textContent = two(Math.floor(elapsed / 600)) + ":" + two(Math.floor(elapsed / 10) % 60) + "." + elapsed % 10;
  }, 100);
  refreshControls();
  if (s.mode === "audio") {
    statusLine("Слушаю…", "После паузы запись останется в памяти вкладки для повторного разбора");
    s.source.connect(s.node).connect(s.context.destination);
  } else if (s.mode === "typing") {
    statusLine("Ввод текста", "Разбор обновляется при вводе. Нажмите Enter для итога.");
    sendTyped(s);
  } else if (s.mode === "replay") {
    statusLine("Повторяю запись…", "Передаю тот же звук в " + lastSource);
    replay(s, recording.chunks);
  } else if (s.mode === "sample") {
    statusLine("Распознаю пример…", "Локальная запись обрабатывается без воспроизведения звука");
  } else {
    statusLine("Разбираю текст…", "Модель получает команду по одному слову");
    const parts = s.text.split(/\s+/);
    let n = 0;
    function next() {
      if (s !== current) return;
      if (n === parts.length) return end(s);
      if (send(s, {type: "text", text: parts.slice(0, ++n).join(" ")})) {
        s.tick = setTimeout(next, 295);
      }
    }
    next();
  }
}

async function start(mode, text = "") {
  if (current || loading || !sessionTools.has(lang)) return;
  const s = current = {mode, text, ready: false, started: 0, level: 0, frames: 0, voice: 0, quiet: 0};
  if (mode === "audio") {
    recording = null;
    s.chunks = [];
  }
  if (mode === "typing") s.edits = 0;
  showNotice();
  clearResult();
  lastMode = mode;
  lastSource = mode === "typing" ? "Ввод текста" : mode === "text" ? "Ввод по словам" :
    lang === "en" ? $("enModel").selectedOptions[0].textContent : $("ruModel").textContent;
  const stt = lang === "en" ? $("enModel").value : "ctc";
  showRevision(-1);
  if (mode !== "typing") textMode(false);
  refreshControls();
  $("timer").textContent = "00:00.0";
  try {
    if (mode === "audio") {
      statusLine("Подключаю микрофон…", "Разрешите доступ к микрофону в браузере");
      await microphone(s);
      if (s !== current) return;
    }
    statusLine("Подключение…", "Подготавливаю локальную модель");
    const scheme = location.protocol === "https:" ? "wss:" : "ws:";
    const socket = s.socket = new WebSocket(scheme + "//" + location.host + "/api/stream");
    watchdog(s, 60000);
    socket.onopen = () => send(s, {type: "start", lang, tools: sessionTools.get(lang),
      mode: mode === "replay" ? "audio" : mode === "typing" ? "text" : mode, trace: true, stt});
    socket.onclose = () => fail(s, "Сервер закрыл соединение до получения результата.");
    socket.onerror = () => fail(s, "Сервер недоступен. Запустите demo.command в папке проекта и обновите страницу.");
    socket.onmessage = event => {
      if (s !== current) return;
      try {
        const row = JSON.parse(event.data);
        watchdog(s);
        if (row.type === "error") return fail(s, row.message || "Ошибка сервера.");
        if (row.type === "ready") return ready(s);
        if (row.type !== "revision" && row.type !== "transcript") return;
        if (typeof row.transcript !== "string" || !Number.isInteger(row.revision)
          || row.revision < 0 || row.revision > historyRows.length) throw new Error();
        if (s.mode === "audio" && row.transcript.trim()) s.heard = true;
        // A final result promotes the last draft. Never invent a second
        // revision, or attach a late prediction to a more recent transcript.
        const previous = historyRows[row.revision];
        if (previous && previous.transcript !== row.transcript) throw new Error();
        const elapsed = (performance.now() - s.started) / 1000;
        historyRows[row.revision] = {elapsed, ...previous, ...row};
        if (row.revision < historyRows.length - 1) return;
        if (row.final) {
          historyRows[row.revision].finalAt = elapsed;
          if (recording && (mode === "audio" || mode === "replay")) {
            recording.results.set(lastSource, row.transcript || "—");
            $("recordInfo").replaceChildren(item("span", "В памяти вкладки · " + number(recording.chunks.length * .05) + " с"));
            for (const [source, value] of recording.results) {
              $("recordInfo").append(item("span", source + " · " + value));
            }
          }
          cursor = historyRows.length - 1;
          finish(s, "Готово");
        } else {
          showRevision(historyRows.length - 1);
        }
      } catch {
        fail(s, "Не удалось обработать ответ сервера.");
      }
    };
  } catch (e) {
    const message = {
      NotAllowedError: "Нет доступа к микрофону. Разрешите запись в настройках браузера или введите текст.",
      NotFoundError: "Микрофон не найден. Подключите устройство или введите текст.",
      NotReadableError: "Не удаётся открыть микрофон. Проверьте, не занят ли он другим приложением."
    }[e.name];
    fail(s, message || e.message || "Не удалось начать запись.");
  }
}

window.addEventListener("pagehide", () => {
  recording = null;
  if (current) finish(current, "Отменено");
  refreshControls();
});
document.addEventListener("visibilitychange", () => {
  if (document.hidden && current?.mode === "audio") finish(current, "Запись остановлена");
});

// The idle waveform is illustrative. During recording the bars reflect the
// microphone's RMS history, with the most recent level at the centre.
function waveform() {
  const canvas = $("wave");
  const ctx = canvas.getContext("2d");
  const levels = new Float32Array(150);
  let width, height, paint, last = 0, lastSample = 0, previous;
  function resize() {
    const ratio = Math.min(window.devicePixelRatio || 1, 2);
    width = canvas.clientWidth;
    height = canvas.clientHeight;
    canvas.width = Math.round(width * ratio);
    canvas.height = Math.round(height * ratio);
    ctx.setTransform(ratio, 0, 0, ratio, 0, 0);
    paint = ctx.createLinearGradient(0, 0, width, 0);
    for (const [stop, hex] of [[0, "#cab8ef"], [.13, "#a181f7"], [.33, "#7950ef"],
      [.5, "#5a23e3"], [.65, "#7845f5"], [.9, "#ad96f7"], [1, "#d4c6ff"]]) {
      paint.addColorStop(stop, hex);
    }
    last = -Infinity;
  }
  new ResizeObserver(resize).observe(canvas);
  resize();
  function draw(now) {
    requestAnimationFrame(draw);
    const live = current?.ready && !current.ended;
    const mic = live && current.mode === "audio";
    if (now - last < (motion.matches ? 160 : live ? 32 : 60)) return;
    if (motion.matches && !live && !previous && Number.isFinite(last) && last > 0) return;
    if (previous !== current) levels.fill(0);
    previous = current;
    last = now;
    if (mic && now - lastSample >= 48) {
      levels.copyWithin(1, 0, levels.length - 1);
      levels[0] = Math.sqrt(current.level);
      lastSample = now;
    }
    const t = motion.matches ? 0 : now * (live ? .006 : .001);
    const n = Math.max(1, Math.round(width / (width > 650 ? 6.2 : 4.7)));
    const gap = width / n;
    ctx.clearRect(0, 0, width, height);
    ctx.lineWidth = gap * .57;
    ctx.lineCap = "round";
    ctx.strokeStyle = paint;
    ctx.beginPath();
    for (let i = 0; i < n; i++) {
      const u = (i + .5) / n, x = width * u;
      const centre = Math.abs(u - .5);
      const bump = (p, spread) => Math.exp(-(((u - p) / spread) ** 2));
      const texture = .69 + .18 * Math.sin(i * 5.2 + t) + .13 * Math.cos(i * 8.15 - t * 1.6);
      const envelope = .11 * bump(.12, .028) + .27 * bump(.20, .04)
        + .63 * bump(.32, .043) + .31 * bump(.39, .03)
        + 1.03 * bump(.49, .053) + .46 * bump(.565, .025)
        + .82 * bump(.653, .04) + .32 * bump(.74, .034) + .15 * bump(.84, .034);
      let energy = envelope * (.89 + .11 * Math.sin(24 * u - 2 * t)) + .028 * Math.sin(u * Math.PI);
      if (mic) {
        const j = Math.floor(centre * n);
        energy = (.02 + .9 * levels[j] + .1 * levels[j + 1]) * (1 - 2.5 * centre * centre);
      }
      const half = .22 + Math.min(.47, energy * texture * .51) * height;
      ctx.moveTo(x, height / 2 - half);
      ctx.lineTo(x, height / 2 + half);
    }
    ctx.stroke();
  }
  requestAnimationFrame(draw);
}

waveform();
selectLanguage(lang);
