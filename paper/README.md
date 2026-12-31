# The Right Tool Still Ranks First

[alphaXiv AI Track](https://www.alphaxiv.org/abs/2612.tool-router-catalog-edits-abstention) · [PDF](toodles.pdf) · [LaTeX source](toodles.tex) · [Frozen evidence](https://github.com/wellWINeo/toodles/tree/933b09699f11528ecd1b8a7417745e802eebbd51) · [Protocol fixed before follow-up inference](https://github.com/wellWINeo/toodles/commit/aaa49b43099d6520e163bb2de55006719dc0b5e2)

The paper reports paired menu edits on the frozen Compact 32 release. E36 was exploratory. E37 was specified before its first predictions, with the original hypothesis known to the AI agent that generated the panel. The joint replication criterion failed. Numeric margin reconstructions and the analysis of transitions in rank are post hoc.

Stepan Uspenskii directed the project. OpenAI Codex designed the detailed interventions, prepared synthetic test inputs, wrote and ran the evaluation code, analyzed the logs, produced the plots and wrote the paper. The manuscript describes those roles on the first and final pages.

## Rebuild

From the repository root, use `make -C paper`. The build uses Python 3.10+ with its standard library and pdfLaTeX from TeX Live. The relevant packages include Latin Modern, Source Sans Pro, LY1, PGF/TikZ, AMS math and fonts, microtype, booktabs, geometry, fancyhdr, titlesec, xcolor and hyperref. The Makefile runs LaTeX twice to resolve cross-references.

The [checks](check.py) compare the manuscript's ranking and refusal counts with the archived decisions. The [figure generator](figures.py) reads the [E36 paired estimates](../results/exp36/review.json), the [E37 results](../results/exp37/summary.json) and the [margin traces](../results/exp37/margins.csv). Rebuilding the document neither downloads weights nor runs the model.

## Recompute the evidence

Use the Mac environment in the [project README](../README.md) to replay inference. Run these commands from the repository root.

```sh
.venv/bin/python -B -m benchmarks.review36 --release
.venv/bin/python -B -m benchmarks.gate36
.venv/bin/python -B -m benchmarks.replication37 --predict
.venv/bin/python -B -m benchmarks.margins37
make -C paper
```

[Experiment 37](../results/exp37/README.md) also supports rescoring saved outputs with NumPy alone. The paper's tables refer to catalog conditions. The code names `rival`, `aligned` and `missing` correspond to partner removed, position control and target absent.
