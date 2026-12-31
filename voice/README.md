# Browser speech recognition

Run `python3 voice/build.py` from the repository root. This standard-library build verifies SHA-256 hashes of all three downloads, caches them in `.local/voice/`, and writes only static assets to `site/voice/`. Publish the whole `site/` directory on HTTPS. Local testing works on localhost. No recognition endpoint or external CDN is needed.

[vosk-browser 0.0.8](https://www.npmjs.com/package/vosk-browser/v/0.0.8) runs in a dedicated Web Worker. The build extracts its bundled worker, disables persistent storage and PCM debug logging, and replaces dynamic Embind wrappers with static closures. The embedded WASM is unchanged. The two [Vosk models](https://alphacephei.com/vosk/models) are repacked with their original README files into archives split at 23 MiB per file. [Third-party notices](NOTICE.txt) and license texts ship with the generated assets.

| Model | Approximate transfer |
|---|---:|
| [English US 0.15](https://alphacephei.com/vosk/models/vosk-model-small-en-us-0.15.zip) | 41 MB |
| [Russian 0.22](https://alphacephei.com/vosk/models/vosk-model-small-ru-0.22.zip) | 46 MB |

The selected model and the shared worker (~4.3 MB before HTTP compression) load on demand. The browser verifies the assembled model against the digest in `models.json`. These sizes exclude Compact 32. Browser memory use is higher than download size. Recognition accuracy differs from the native GigaAM demo.

Press **Start** and wait for **Speak now** beside the stop button. The demo asks for permission and loads the speech model in parallel. If permission arrives first, the browser may show its microphone indicator. The track stays muted until the model and audio worklet are ready. **Cancel** stops setup. Switching languages or leaving the tab also stops microphone use.

## API

Call `createSpeech` from a microphone control. It returns a reusable recognizer for one language. The audio worklet forwards 50 ms batches to the local decoder. Each transcript replaces the previous one. A detected endpoint, a manual stop or the 20-second limit produces one final result. An empty string indicates that no speech was recognized.

```js
import { createSpeech } from "./voice/voice.js";

const speech = await createSpeech("en", message => console.log(message));
await speech.start((text, isFinal) => console.log({text, isFinal}), console.error);
```

- `speech.stop()` finishes capture and delivers the final transcript asynchronously.
- `speech.abort()` cancels capture without a final transcript.
- `speech.dispose()` also releases the model. Call it when changing languages.

For parallel setup, the [demo](../site/app.js) calls `requestMicrophone(signal)` and `createSpeech(lang, onProgress, signal)` on the same click. It passes the resulting muted stream to `speech.start(onTranscript, onError, stream)`. Abort the signal on cancellation or failure to stop downloads and release any granted stream, even if permission arrives late.

Microphone use needs browser permission, AudioWorklet and a secure context. When setting a Content Security Policy, allow workers and scripts from the same origin, WebAssembly compilation and connections to the same origin and `blob:` URLs. Audio stays inside the browser.

## Local smoke test

Install `playwright-core` 1.58.2 and matching Chromium. Supply a PCM WAV containing a clear short command followed by at least three seconds of silence. Run `node voice/smoke.cjs en input.wav` or switch to `ru`. The test uses Chromium's simulated microphone, a loopback server and local files. It checks that only the requested language loads, interim and final transcripts arrive, the object can be reused, and manual stop and cancellation work. It does not evaluate word error rate.

The [site check](../browser/site-smoke.cjs) simulates delayed and denied permission, cancellation, retry and language changes even without an audio file. Optional English kitchen-light and Russian ten-minute timer WAVs play only after the recording cue appears. With the built site running locally, use `node browser/site-smoke.cjs http://127.0.0.1:8795/ light.wav ru.wav`.
