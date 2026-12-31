# Compact 32 in a Web Worker

The static demo loads the same [bilingual ZIP](../results/exp32/compact32.zip) as the Mac release. A separate worker runs the Python router, argument decoder and validation code through Pyodide. The worker accepts transcripts, including interim revisions. It returns a proposal and diagnostics. It has no facility for executing the selected tool.

## Build

From the repository root, run the following command using Python 3.9 or later.

```sh
python3 browser/build.py
```

This populates `site/engine/` and `site/engine.js`. The first build retrieves pinned Pyodide, NumPy and lzma artifacts and license files. The script checks SHA-256 digests and reuses matching local files. The worker, model and interpreter all load from the same origin. No CDN or Python server is required at inference time. The files in `site/engine/` total approximately 17.5 MB before HTTP compression. The speech recognizer and site assets are separate.

Serve the built site via HTTP on localhost or HTTPS on a static host. Preserve the `engine/` directory and serve `.wasm` as `application/wasm`. Opening an HTML file directly from disk will prevent the browser from loading the worker.

## API

```js
import { createEngine } from './engine.js'

const engine = await createEngine(console.log)
const tools = await engine.tools('en')
const {result, trace} = await engine.predict('en', 'set timer for fifteen minutes', tools)
console.log(result) // {status: 'call', tool: 'set_timer', arguments: {seconds: 900}}
console.log(trace.candidates, trace.threshold, trace.passes)
engine.close()
```

Reuse the worker and pass the current full transcript on each revision. The first request for a language initializes its weights. The two most recent language/catalog combinations are cached. Inputs support English and Russian, up to 24 recognized words, and 1–32 tool definitions. See [catalog.json](catalog.json) for examples. The worker accepts a new catalog on every invocation. It does not evaluate arbitrary JavaScript or Python from the input.

## Implementation and limits

* [build.py](build.py) leaves the frozen archive unchanged. It creates a separate `backend.zip` with the [NumPy layers](numpy_backend/), [bridge](runtime.py) and [demo adapters](../benchmarks/live_adapter.py). Only the worker sees the compatibility modules under the `mlx` import name.
* The decoder uses FP32 NumPy operations on CPU. The browser accumulates the small lexical similarity products in double precision before the router casts features to FP32. Wasm rounding near a tree split can otherwise change the selected branch. The weights and decision thresholds are unchanged. Identical predictions on a sample do not guarantee identical intermediate scores on all devices.
* The [demo adapters](../results/live/README.md) can check a second phrasing of a switch or clock request, extract short room and place names and normalize timer units. The published Compact 32 measurements predate these additions.
* The app passes a fourth argument of `true` to `predict` only for speech. With the original English catalog this enables narrow corrections for common Vosk substitutions in timer and switch requests. Typed inputs and edited catalogs skip them. Inspect `trace.transcript` and `trace.normalized` when a revision is rewritten.
* The worker only receives text. The microphone, speech recognition and endpoint policy belong to the application. Candidate scores and intermediate argument projections are diagnostic values. They have no probability calibration.

## Chromium checks

To verify the built assets, use Node.js and Python 3.10+ for replay. From the repository root, run the following commands.

```sh
npm install --prefix .local/browser-tests --no-save playwright-core@1.58.2
.local/browser-tests/node_modules/.bin/playwright-core install chromium
NODE_PATH=.local/browser-tests/node_modules node browser/smoke.cjs --parity
```

Set `PYTHON` if `python3` is older than 3.10. The test serves only worker assets on a temporary loopback port and blocks outside requests. It exercises timers, cancellation, a missing tool, custom schemas, invalid input and both languages. The optional `--parity` flag checks the output objects from 352 English and 352 Russian inputs against archived Compact 32 MLX predictions. This measures implementation agreement independently of whether either model output is correct.
