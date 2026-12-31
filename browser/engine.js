// The worker owns the model and the interpreter. No inference API is required.
export async function createEngine(onProgress = () => {}) {
  const worker = new Worker(new URL('./engine/worker.js', import.meta.url))
  const pending = new Map()
  let sequence = 0
  let failure

  function close(error = new Error('Inference worker closed')) {
    failure = error
    worker.terminate()
    for (const {reject} of pending.values()) reject(error)
    pending.clear()
  }

  function send(message) {
    return new Promise((resolve, reject) => {
      if (failure) return reject(failure)
      const id = ++sequence
      worker.postMessage({id, ...message})
      pending.set(id, {resolve, reject})
    })
  }

  worker.onerror = event => close(new Error(event.message || 'Inference worker failed'))
  worker.onmessageerror = () => close(new Error('Invalid inference worker response'))
  worker.onmessage = ({data}) => {
    if (data.progress) {
      onProgress(data.progress)
      return
    }
    const job = pending.get(data.id)
    if (!job) return
    pending.delete(data.id)
    if (data.error) job.reject(new Error(data.error))
    else job.resolve(data.value)
  }

  try {
    const defaults = await send({init: true})
    return {
      async tools(lang) {
        if (lang !== 'en' && lang !== 'ru') throw new Error('Unknown language')
        return structuredClone(defaults[lang])
      },
      async predict(lang, text, tools, speech=false) {
        if (lang !== 'en' && lang !== 'ru') throw new Error('Unknown language')
        if (typeof text !== 'string' || text.length > 1024) throw new Error('Expected up to 1024 characters')
        const catalog = JSON.stringify(tools === undefined ? defaults[lang] : tools)
        if (!catalog || catalog.length > 65536) throw new Error('Expected a catalog of up to 65536 characters')
        const demoSpeech = speech && lang === 'en' && catalog === JSON.stringify(defaults.en)
        return send({lang, text, catalog, demoSpeech})
      },
      close: () => close(),
    }
  } catch (error) {
    close(error)
    throw error
  }
}
