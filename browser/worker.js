'use strict'

let predict

async function loadAsset(name) {
  const response = await fetch(name)
  if (!response.ok) throw new Error(`Could not load ${name} (HTTP ${response.status})`)
  return response.arrayBuffer()
}

async function start() {
  self.postMessage({progress: 'Loading WebAssembly'})
  importScripts('./pyodide.js')
  const [py, release, backend, catalog] = await Promise.all([
    loadPyodide({indexURL: new URL('./', self.location.href).href}),
    loadAsset('compact32.zip'),
    loadAsset('backend.zip'),
    loadAsset('catalog.json'),
  ])
  self.postMessage({progress: 'Loading NumPy'})
  await py.loadPackage(['numpy', 'lzma'])
  self.postMessage({progress: 'Opening Compact 32'})
  py.unpackArchive(release, 'zip')
  py.unpackArchive(backend, 'zip')
  predict = py.runPython('from browser_runtime import predict\npredict')
  return JSON.parse(new TextDecoder().decode(catalog))
}

self.onmessage = async ({data}) => {
  const {id, init, lang, text, catalog, demoSpeech} = data
  try {
    const value = init ? await start() : JSON.parse(predict(lang, text, catalog, !!demoSpeech))
    self.postMessage({id, value})
  } catch (error) {
    const message = error.message || String(error)
    self.postMessage({id, error: message.trim().split('\n').at(-1)})
  }
}
