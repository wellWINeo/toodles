# Experiment 42 · TACT and Toodles on small English catalogs

[Original TACT](tact.json) made more exact calls than [Toodles 39](v39.json) on the new catalogs, **39/48 versus 27/48**. Removing the target tool changed the comparison. Toodles solved both halves of 27/48 pairs, TACT 4/48. Each pair requires the exact call with the tool present and explicit abstention on the same text with the tool missing.

## New requests

An AI agent specified the three catalogs, 12 functions, 48 supported commands and 24 nearby unsupported requests in [fresh42.json](../../benchmarks/fresh42.json) before any runs. The [generator](../../benchmarks/peers42.py) rotates a four-function menu to balance target positions, removes the target for the paired refusal, and adds a nearby request, cancellation or prohibition. This gives 96 distinct texts and 144 decisions. The [input lock](inputs.json) covers the ordered schemas, requests and labels. Commands share templates, so rates here describe the panel and cannot estimate production error rates.

| System | Exact / 48 ↑ | False / 96 ↓ | Explicit refusals / 96 ↑ | Pairs / 48 ↑ |
|---|---:|---:|---:|---:|
| [Compact 32 demo baseline](base.json) | 17 | 2 | 94 | 16 |
| Toodles 39 | 27 | 1 | 95 | 27 |
| TACT | 39 | 82 | 12 | 4 |

| System | Studio switches / 16 | Travel lookups / 16 | Kitchen settings / 16 | False when missing / 48 | False on near / 24 | False on cancellation or prohibition / 24 |
|---|---:|---:|---:|---:|---:|---:|
| Compact 32 demo baseline | 0 | 5 | 12 | 1 | 1 | 0 |
| Toodles 39 | 4 | 10 | 13 | 0 | 1 | 0 |
| TACT | 11 | 15 | 13 | 41 | 17 | 24 |

No normalized command matched the earlier English panels 8 or 10–35. One name and description, `city_clock`, appeared in catalog 24 with a different required key. Keeping the original menus but excluding that target from scoring yields 35/44 exact and 75/88 false for TACT, 25/44 and 1/88 for 39, and 16/44 and 2/88 for the demo baseline. This is a post-hoc check. Overlap with training and pretraining remains possible.

[Post-hoc ranking analysis](diagnostic.json) found the right tool uniquely first in 46/48 supported commands for 39. On the 16 items where only TACT was exact, 39 had the right leader 15 times. Eight leaders fell below threshold, the argument guard rejected one, five had incomplete arguments and one returned a truncated name. Both systems were exact on 23 items, only 39 on four, and neither on five. These results motivate experiments on verification and argument boundaries. They do not establish that lowering a global threshold is safe.

## Reusing older panels

Each cell gives exact calls and false calls. The panels differ in complexity and refusal mix. Avoid pooling them.

| English text panel | Demo baseline | Toodles 39 | TACT |
|---|---:|---:|---:|
| 38 synthetic, later used for development | 5/20 · 1/20 | 20/20 · 0/20 | 14/20 · 18/20 |
| 39 synthetic validation | 4/15 · 0/15 | 12/15 · 0/15 | 11/15 · 13/15 |
| 38 targeted MASSIVE test, later used for development | 0/15 · 0/16 | 13/15 · 0/16 | 9/15 · 14/16 |
| 38 template transfer | 0/36 · 11/72 | 36/36 · 0/72 | 21/36 · 64/72 |

The [experiment 38 notes](../exp38/README.md) document sampling, licenses and schema constraints. TACT produced zero explicit refusals on the transfer negatives. Eight of its 72 responses to negatives had no schema-valid call and also did not abstain. A low false-call count alone would miss this behavior.

## Measurement

All models saw the same JSON and the same final text, with no audio, speech normalization or examples. Toodles used the published Compact 32 weights with the demo timer adapter in the baseline and the [experimental inference adapters](../../benchmarks/pair38.py) in 39. Their shared 14 model files occupy 1,932,027 bytes for both languages. Original TACT used 2,397,580 bytes of packed weights and 2,458,093 bytes including tokenizer and config. Sizes exclude code, dependencies and inference memory. TACT uses the [original serializer](https://github.com/Glimmer-X/TACT-tiny-function-calling-model/blob/194f93902d60180a5ff8990407bc165dcbac7a5b/tact/text.py), which omits field descriptions. It ran one query at a time with its own parser and no added abstention rules. The runner checks source revision, file hashes and catalog length limits.

The [release scorer](../../tools/check_release.py) and [original comparison scorer](../../benchmarks/compare8.py) independently verify exact calls, valid proposals and refusals. An exact call requires one correct function, complete keys and correctly typed values. String comparison ignores case and repeated whitespace. A false call is any valid proposal on a negative, including one among several calls. Incomplete and invalid predictions receive no abstention credit. Full per-request predictions, including malformed outputs, are in the three logs.

## Reproduction

Run from the repository root with Python 3.12. The TACT implementation uses a separate environment with torch 2.16.0, numpy 2.5.5, sentencepiece 0.2.3 and safetensors 0.8.0. The optional fetch command in `benchmarks.compare8` pins the source and weights from the original project. Toodles uses the Mac environment described in the [project README](../../README.md). The natural panel additionally requires the checked local MASSIVE archive. To skip it, append `--panels fresh holdout validation transfer` to each check and run command. Store partial reruns separately if preserving all previously recorded panels.

```sh
.local/ru/venv/bin/python -B -m benchmarks.compare8 fetch
.venv/bin/python -B -m benchmarks.peers42 check
.local/ru/venv/bin/python -B -m benchmarks.peers42 run --name tact
.venv/bin/python -B -m benchmarks.peers42 run --name base
.venv/bin/python -B -m benchmarks.peers42 run --name v39
.venv/bin/python -B -m benchmarks.peers42 diagnose
.venv/bin/python -B -m unittest discover -s tests -p test_peers42.py
```

A separate local model can use `python -B -m benchmarks.peers42 run --name candidate --adapter my_module:bind --panels fresh`. The callable `bind("en", tools)` returns a function receiving a text string, or a session with `.predict(text)`. It receives no target labels. Each prediction uses the project's `status`, `tool`, and `arguments` fields. The Python entry point `evaluate("fresh", engine.open)` returns the same scores and results in memory.
