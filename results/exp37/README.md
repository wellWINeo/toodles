# Compact 32 on a new panel of related tools

[Protocol and inputs locked before inference](https://github.com/wellWINeo/toodles/commit/aaa49b43099d6520e163bb2de55006719dc0b5e2) · [Paired inputs](panel.tsv) · [Context bank](context.tsv) · [Generator and analysis](../../benchmarks/replication37.py) · [Statistics](summary.json)

The joint replication criterion failed. Replacing a related tool reduced the number of exact calls in both languages, but the Russian interval includes zero. Each row has 144 distinct synthetic texts tested in three menus. Intervals describe paired resampling of 24 target families, conditional on the chosen backgrounds.

| Language | Exact with control edit | Exact with rival edit | Difference in percentage points | Losses / gains | Families worse / tied / better |
|---|---:|---:|---:|---:|---:|
| EN | 192/432 | 158/432 | −7.87 [−12.96, −3.47] | 34 / 0 | 9 / 15 / 0 |
| RU | 222/432 | 206/432 | −3.70 [−9.26, +1.63] | 25 / 9 | 7 / 15 / 2 |

Every lost exact call became an explicit refusal with the target still ranked first but below threshold. As additional descriptive checks, those losses involved 12 distinct English texts and nine Russian texts. Valid but wrong calls also dropped, from 15 to zero in English and six to zero in Russian. The target-removed arm produced 19 and 46 valid false calls out of 432 respectively. Those are conditional on this particular negative construction.

Each [English](en.jsonl) or [Russian](ru.jsonl) record uses an ID of the form `tool/context/phrase`, with context indexed from zero and phrase from one. Each condition contains the prediction, top candidate and selector reason. Match records to the ordered tools and text returned by `batches(lang)`. The original and control arms yielded identical predictions. Rival and aligned predictions also agreed for every item.

## Reproduction

Use the repository root, CPython 3.12 and NumPy as pinned in [requirements.txt](../../requirements.txt). The last two commands additionally use MLX on Apple Silicon. The first command verifies the input and model hashes and recomputes the summary from the two logs. The second runs the pairing and scoring tests. The third compares every archived result against a new inference pass. The last one writes a new set of results into a previously unused location.

```sh
.venv/bin/python -B -m benchmarks.replication37
.venv/bin/python -B -m unittest discover -s tests -p test_replication37.py
.venv/bin/python -B -m benchmarks.replication37 --predict
.venv/bin/python -B -m benchmarks.replication37 --generate --output .local/replication37
```
