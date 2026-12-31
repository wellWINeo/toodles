---
language:
  - en
  - ru
datasets:
  - AmazonScience/massive
tags:
  - function-calling
  - tool-use
  - mlx
  - research
---

# Toodles Compact 32

Give Toodles a short English or Russian command and a list of tools. It proposes one structured call, reports missing arguments with `incomplete`, or returns `no_call`. You can supply new tool descriptions at runtime without retraining.

The **strict** release includes separate English and Russian weights. The 14 model files total **1,932,027 bytes**. Speech recognition runs separately. A voice application can send the full transcript as it changes, including corrections. Each prediction replaces the previous draft. Toodles never executes a tool.

[Live demo](https://toodles.playground.uspenskiy.tech/) · [Source code](https://github.com/wellWINeo/toodles) · [Benchmark methods and results](https://github.com/wellWINeo/toodles/blob/main/docs/benchmarks.md)

The browser demo runs Compact 32 locally with a NumPy backend and Vosk for speech. It also normalizes English minute-based timer requests for routing when a single timer expects seconds. The benchmarks below use the frozen MLX model with text input.

## Try it locally

Download `compact32.zip` from **Files and versions**. It contains the Python runtime and the same weights available individually under `results/models/`. The custom loader uses MLX and NumPy. The following example was tested on Apple Silicon with Python 3.12.

```sh
unzip -q compact32.zip -d toodles-compact32
cd toodles-compact32
python3.12 -m venv .venv
.venv/bin/python -m pip install -r requirements.txt
.venv/bin/python - <<'PY'
from benchmarks.pair32 import Engine

def tool(name, description):
    field = {"type": "integer", "description": "Level in percent"}
    return {
        "name": name,
        "description": description,
        "parameters": {
            "type": "object",
            "properties": {"level": field},
            "required": ["level"],
        },
    }

session = Engine().open("en", [
    tool("brightness", "Set screen brightness"),
    tool("volume", "Set speaker volume"),
])
print(session.predict("Set speaker volume to 37 percent"))
print(session.predict("Set speaker volume to 37 percent never mind"))
PY
```

```text
{'status': 'call', 'tool': 'volume', 'arguments': {'level': 37}}
{'status': 'no_call'}
```

Use `"ru"` with Russian descriptions and commands. The runtime accepts up to 24 words and 1–32 tools. Each tool takes zero to three required fields of type `integer`, `boolean`, or `string`. String extraction targets single words. Describe the action, object and units explicitly.

## Evaluation

Each row covers four synthetic catalogs with **64 new tools** and ten tools per request. An exact call requires the correct function, argument values and types. A false call is a schema-valid proposal on a request that should be declined. The denominators differ because the test repeats supported requests with the target tool removed and adds other negatives.

| System | Exact calls ↑ | False calls ↓ |
|---|---:|---:|
| Compact 32 EN | 225/512 (43.9%) | 54/896 (6.03%) |
| Compact 32 RU | 266/512 (52.0%) | 56/896 (6.25%) |
| [TACT](https://huggingface.co/Glimmer-X/TACT-tiny-function-calling-model) EN | 219/512 (42.8%) | 816/896 (91.07%) |

These are text tests. The English accuracy difference versus TACT is inconclusive. The 95% paired bootstrap interval spans −9.18 to +10.74 percentage points. TACT was evaluated as shipped, with no added rejection model. Results on the last two catalogs informed the choice of release.

**The model often declines valid commands.** On a separate, manually selected MASSIVE 1.1 test subset with new schemas it got 19/64 exact calls in English and 7/64 in Russian. TACT got 28/64 in English. Replacing a similar tool can trigger a refusal even when the requested tool remains available. Test each catalog with supported, unsupported and cancelled commands. Validate arguments and confirm consequential actions after the utterance ends.

## Architecture and data

The router scores each command and schema against a learned refusal option, then compares competing descriptions. It combines lexical features, learned classifiers and language-specific rules. A Transformer with shared weights across passes locates argument values in the transcript. The decoder matrices use 5-bit codes for storage and expand to FP32 during loading.

Training used synthetic commands and normalized examples from [MASSIVE 1.1](https://github.com/alexa/massive) ([FitzGerald et al., 2022](https://arxiv.org/abs/2204.08582)), mapped to project-specific tool schemas. MASSIVE includes and localizes text from SLURP ([Bastianelli et al., 2020](https://aclanthology.org/2020.emnlp-main.588/)). Both text sources use [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/). The final action classifier gives extra weight to hard negatives.

Static word features draw on [multilingual MiniLM](https://huggingface.co/sentence-transformers/paraphrase-multilingual-MiniLM-L12-v2), [the English MiniLM vocabulary](https://huggingface.co/sentence-transformers/all-MiniLM-L6-v2) and [multilingual E5-small](https://huggingface.co/intfloat/multilingual-e5-small). Inference requires no downloads of those models.

**Artifact integrity** · `compact32.zip` contains 2,201,293 bytes when unpacked, excluding dependencies. Its SHA-256 digest is `514437fde0ad1f5924db0e83f5a7abc45e626c6e376c7ba5b01982beadf02d96`.
