# Toodles · Compact 32

A 1.93 MB English and Russian model for turning a changing transcript into a structured tool call. Supply your own function descriptions and argument schemas. Each revision produces a new proposal, an incomplete result or `no_call`. The demo never executes a function.

[Live demo](https://toodles.playground.uspenskiy.tech/) · [Hugging Face](https://huggingface.co/wellwineo/toodles-compact-32) · [Download Compact 32](https://huggingface.co/wellwineo/toodles-compact-32/resolve/main/compact32.zip?download=true) · [Benchmarks](docs/benchmarks.md) · [Обзор экспериментов на русском](results/exp36/review.md)

```text
Turn on the lights in the kitchen
→ {"status":"call","tool":"set_light","arguments":{"room":"kitchen","on":true}}

Never mind
→ {"status":"no_call"}
```

## Run the browser demo

The static site runs inference and speech recognition in separate Web Workers. Type a command, speak, or replay a phrase word by word. Open **Trace** to inspect the candidate scores, the decision threshold and the decoder passes. Use **8 tools** to edit the catalog.

Build with Python 3.12 from the repository root. The first build downloads pinned dependencies and both speech models. A local static file server lets the browser load workers and request microphone access.

```sh
python3.12 tools/build_site.py
python3.12 -m http.server 8795 --directory site --bind 127.0.0.1
```

Open [localhost:8795](http://127.0.0.1:8795/). The page loads about 17.5 MB for the text runtime and model before HTTP compression. The first microphone session adds Vosk for the selected language, about 45 MB in English or 50 MB in Russian including the shared worker. The browser sends neither audio nor commands to an inference API. Speech recognition quality varies. Edit the transcript to check a routing error separately.

Press **Start** to request microphone access and load the recognizer in parallel. Wait for the green **Speak now** cue before speaking. The audio track stays disabled during setup. Press **Cancel** to stop setup or **Stop** to finish a command.

GitHub Actions tests the packaged demo in Chromium. Cloudflare Pages builds the production site directly from `main`. Run `nix develop` for the [publishing workflow](docs/publishing.md). The shell provides `hf`, `wrangler` and Python with the Hugging Face Hub library.

[Browser inference](browser/README.md) · [Offline speech](voice/README.md)

The [live inference adapter](results/live/README.md) handles short room and place names, alternative word order and timer abbreviations such as `10 secs` or `2 mins and 5 secs`. Try `turn off light in living room` and inspect the second check in Trace. Run `python3.12 -m browser.preview39` to reproduce the [earlier experiment](results/exp38/README.md).

## Research on new tools

On the [latest bilingual catalogs](results/exp46/README.md), the demo ranked the correct tool first for 45/48 supported English requests. Only 16 passed selection and 5 had all arguments correct. An [experimental threshold](results/exp47/README.md) raised this to 23 selections and 8 exact calls, with 2 false calls in 96 negatives. TACT got 34 exact calls and 83 false calls. These small synthetic panels test specific types of transfer.

The experiments cover [learned span boundaries](results/exp41/README.md), [TACT](results/exp42/README.md), [KMINI and S6 routers](results/exp43/README.md), [argument evidence before abstention](results/exp44/README.md) and [conflicting instructions and quantities](results/exp45/README.md). The published demo retains its original thresholds.

## Use the model in Python

For Apple Silicon, Python 3.12 and MLX, run these commands from the checkout. The [standalone ZIP](results/exp32/compact32.zip) also works without the training code. See the [model card](hub/README.md) for a complete custom schema example.

```sh
python3.12 -m venv .venv
.venv/bin/python -m pip install -r requirements.txt
.venv/bin/python - <<'PY'
from benchmarks.pair32 import Engine
from toodles.runtime import default_tools

model = Engine()
session = model.open("en", default_tools("en"))
for text in ("turn on", "turn on the lights in the kitchen", "never mind"):
    trace = {}
    print(session.predict(text, trace=trace))
PY
```

Reuse the session until the language or catalog changes. Send the full revised text each time. Wait for a confirmed end of speech before accepting a proposal. Validate all fields and obtain confirmation before consequential actions.

The optional Mac preview uses `requirements-demo.txt` and [GigaAM](speech/ru/README.md) for microphone input. Launch with [preview.command](preview.command) or `.venv/bin/python -m benchmarks.preview20` and open [127.0.0.1:8769](http://127.0.0.1:8769/). The original sample recordings are excluded. Both demos use the [live adapter](benchmarks/live_adapter.py) on top of the original weights. The frozen evaluation uses the original model without that adapter.

## What fits in 1.93 MB?

The 14 model files include separate English and Russian weights and dictionaries. A learned verifier compares each command and schema with a refusal option. Contextual classifiers then compare competing tools. A shared Transformer decoder extracts arguments over four passes. Its packed 5-bit weights expand to FP32 during loading. The Python source takes the uncompressed package to 2.20 MB. Speech recognition, libraries and runtime memory are separate.

The model accepts **1–32 localized tools**, one command up to 24 words and up to three required fields per tool. Fields can be integers, booleans or single-word strings. Multi-step requests, optional fields and nested schemas are outside the current scope.

## How well does it transfer?

Four synthetic catalogs contain 64 new functions. Each language includes 512 supported requests and 896 cases requiring abstention. An exact call requires the correct function and every typed argument. A false call is a schema-valid proposal on a negative case.

| System | Exact calls ↑ | False calls ↓ |
|---|---:|---:|
| Compact 32 · EN | 225/512 (43.9%) | 54/896 (6.03%) |
| [TACT](https://huggingface.co/Glimmer-X/TACT-tiny-function-calling-model) · EN | 219/512 (42.8%) | 816/896 (91.07%) |
| Compact 32 · RU | 266/512 (52.0%) | 56/896 (6.25%) |

These text tests show a large difference in abstention. The English exact-call difference is inconclusive. The 5% false-call target remains unmet. On a separate selection of natural English commands from MASSIVE, TACT got 28/64 exact calls and Compact 32 got 19/64. A related tool disappearing from a menu can also trigger a refusal even when the requested tool is present. See the [evaluation protocol and confidence intervals](docs/benchmarks.md).

## Catalog sensitivity

[The Right Tool Still Ranks First on alphaXiv AI Track](https://www.alphaxiv.org/abs/2612.tool-router-catalog-edits-abstention) · [PDF](paper/toodles.pdf) · [Source and reproduction instructions](paper/README.md)

The [follow-up study](results/exp37/README.md) tests whether removing a related function affects calls to a tool that remains available. We fixed the [protocol](docs/protocol37.md) and 24 new bilingual action families before inference. Across 432 paired cases per language, exact calls fell by 7.87 percentage points in English and 3.70 in Russian. The Russian interval includes zero, so the joint replication criterion failed. All 59 lost exact calls became refusals while the correct function still ranked first. These are synthetic text requests repeated across menus.

## Verify the release

The first command needs only Python 3.10+ and checks file digests and 7,040 stored predictions. The remaining commands use the Mac environment with `requirements-demo.txt`, including MLX and aiohttp.

```sh
python3.12 tools/check_release.py
.venv/bin/python -B tools/check_release.py --predict
.venv/bin/python -B -m benchmarks.review36 --release
.venv/bin/python -B -m unittest discover -s tests
```

The [benchmark sources](benchmarks/) retain the numbered experiments so the origin of each runtime component is traceable. The release includes the primary prediction logs, selected research reports and the frozen model. Older training checkpoints, machine-specific manifests, raw corpora and scratch runs stay out of version control. Some research scripts and tests need those additional inputs. The public verification commands above work without them.

See [third-party sources and notices](NOTICE.txt) for model and data provenance.
