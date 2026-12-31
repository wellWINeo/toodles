// Only the selected locale is fetched. Microphone samples flow from the audio
// worklet to the Vosk worker and are never included in an HTTP request.
const asset = path => new URL(path, import.meta.url);

async function get(path) {
  const response = await fetch(asset(path));
  if (!response.ok) throw new Error(`Could not load ${path} (HTTP ${response.status})`);
  return response;
}

async function archive(lang, report) {
  const manifest = await (await get("models.json")).json();
  const {size, parts, sha256} = manifest[lang];
  const bytes = new Uint8Array(size);
  const title = lang === "ru" ? "Загрузка русской модели речи" : "Loading English speech model";
  let offset = 0;
  let previous = -1;
  for (const part of parts) {
    const reader = (await get(part)).body.getReader();
    for (;;) {
      const {value, done} = await reader.read();
      if (done) break;
      bytes.set(value, offset);
      offset += value.length;
      const progress = Math.floor(offset / size * 100);
      if (progress !== previous) report(`${title} · ${progress}%`);
      previous = progress;
    }
  }
  const hash = new Uint8Array(await crypto.subtle.digest("SHA-256", bytes));
  if (offset !== size || Array.from(hash, b => b.toString(16).padStart(2, "0")).join("") !== sha256) {
    throw new Error("Speech model integrity check failed");
  }
  return new Blob([bytes], {type: "application/gzip"});
}

async function load(lang, report) {
  report(lang === "ru" ? "Подготовка распознавания речи" : "Preparing offline speech recognition");
  const model = await archive(lang, report);
  report(lang === "ru" ? "Запуск распознавания речи" : "Starting offline speech recognition");
  const worker = new Worker(asset("vosk-worker.js"));
  const modelUrl = URL.createObjectURL(model);
  let timeout;
  try {
    await new Promise((resolve, reject) => {
      timeout = setTimeout(() => reject(new Error("Speech model did not start")), 60000);
      worker.onerror = event => reject(new Error(event.message || "Speech worker failed"));
      worker.onmessage = ({data}) => {
        if (data.event === "load" && data.result) resolve();
        else reject(new Error(data.error || "Cannot initialize Vosk"));
      };
      worker.postMessage({action: "set", key: "logLevel", value: -2});
      worker.postMessage({action: "load", modelUrl});
    });
    return worker;
  } catch (error) {
    worker.terminate();
    throw error;
  } finally {
    URL.revokeObjectURL(modelUrl);
    clearTimeout(timeout);
  }
}

function releaseMic(session) {
  clearTimeout(session.deadline);
  clearTimeout(session.flushTimer);
  if (session.node) {
    session.node.port.close();
    session.node.disconnect();
  }
  session.source?.disconnect();
  session.stream?.getTracks().forEach(track => track.stop());
  if (session.context && session.context.state !== "closed") session.context.close().catch(() => {});
}

export async function createSpeech(lang, onProgress = () => {}) {
  if (lang !== "en" && lang !== "ru") throw new Error("Unknown speech language");
  if (!globalThis.isSecureContext || !navigator.mediaDevices?.getUserMedia || !globalThis.AudioWorkletNode) {
    throw new Error("Microphone access requires HTTPS or localhost and a browser with AudioWorklet");
  }
  const worker = await load(lang, onProgress);
  let nextId = 0;
  let disposed = false;
  let active;

  function abort() {
    const session = active;
    if (!session) return;
    active = undefined;
    releaseMic(session);
    clearTimeout(session.finalTimer);
    if (session.created) worker.postMessage({action: "remove", recognizerId: session.id});
  }

  function finish(text) {
    const {onTranscript} = active;
    abort();
    onTranscript(text, true);
  }

  function fail(error) {
    if (!active) return;
    const {onError} = active;
    abort();
    onError(error);
  }

  function flush() {
    if (!active || active.flushing) return;
    active.flushing = true;
    releaseMic(active);
    worker.postMessage({action: "retrieveFinalResult", recognizerId: active.id});
    active.finalTimer = setTimeout(() => fail(new Error("Speech decoding timed out")), 8000);
  }

  function stop() {
    if (!active || active.ending) return;
    if (!active.node) return finish("");
    active.ending = true;
    // Flush the last incomplete worklet batch before requesting the final
    // transcript. Suspended contexts may never answer the worklet message.
    active.node.port.postMessage("stop");
    active.flushTimer = setTimeout(flush, 150);
  }

  worker.onerror = event => {
    disposed = true;
    fail(new Error(event.message || "Speech worker failed"));
    worker.terminate();
  };
  worker.onmessage = ({data}) => {
    // The pinned worker also sends an empty acknowledgement on creation.
    if (!active || data?.recognizerId !== active.id) return;
    if (data.event === "error") return fail(new Error(data.error || "Speech recognition failed"));
    if (data.event === "result") {
      const text = data.result.text.trim();
      // Vosk can emit empty endpoints during initial silence.
      if (text || active.flushing) finish(text);
    } else if (data.event === "partialresult") {
      const text = data.result.partial.trim();
      if (text !== active.last) {
        active.last = text;
        active.onTranscript(text, false);
      }
    }
  };

  async function start(onTranscript, onError) {
    if (disposed) throw new Error("Speech worker is closed");
    abort();
    const session = {id: String(++nextId), onTranscript, onError, last: ""};
    active = session;
    try {
      const stream = await navigator.mediaDevices.getUserMedia({
        audio: {channelCount: 1, echoCancellation: false, noiseSuppression: false, autoGainControl: false},
      });
      if (active !== session) {
        stream.getTracks().forEach(track => track.stop());
        return;
      }
      session.stream = stream;
      const context = session.context = new AudioContext();
      await context.audioWorklet.addModule(asset("capture.js"));
      if (active !== session) return;
      const source = session.source = context.createMediaStreamSource(stream);
      const node = session.node = new AudioWorkletNode(context, "toodles-capture", {
        channelCount: 1, channelCountMode: "explicit",
      });
      const recognizerId = session.id;
      const sampleRate = context.sampleRate;
      worker.postMessage({action: "create", recognizerId, sampleRate});
      session.created = true;
      node.port.onmessage = ({data}) => {
        if (active !== session || session.flushing) return;
        if (data === null) return flush();
        worker.postMessage({action: "audioChunk", recognizerId, sampleRate, data}, [data.buffer]);
      };
      node.onprocessorerror = () => {
        if (active === session) fail(new Error("Microphone processing failed"));
      };
      stream.getAudioTracks()[0].onended = () => {
        if (active === session) stop();
      };
      source.connect(node).connect(context.destination);
      session.deadline = setTimeout(stop, 20000);
      await context.resume();
    } catch (error) {
      if (active === session) fail(error);
    }
  }

  function dispose() {
    abort();
    disposed = true;
    worker.terminate();
  }

  return {start, stop, abort, dispose};
}
