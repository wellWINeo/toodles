# Experiment 37 · New commands and matched substitutions

This is a prospective follow-up to the exploratory [experiment 36](../results/exp36/review.md). Freeze the two TSVs and the generator before measuring predictions. No fitting, threshold search, exclusions or retries with rephrased examples. Use the released Compact 32 strict model and final text. Verify the archive and all 14 files with `tools.check_release.verify_files`. The [input hashes](../results/exp37/inputs.json) cover the TSVs and generated per-language inputs, including ordered menus, expected calls and the case keys. Use CPython 3.12 from the repository root.

## Panel

An AI coding agent composed [24 new bilingual action families](../results/exp37/panel.tsv) knowing the prior observation but without inspecting model predictions on these items. Each family has two actions on one subject, three aligned EN/RU requests per action and three menu contexts per request. Each language has 144 distinct requests, 432 cases per condition. In 12 families the functions have no fields. The other 12 require a single integer `value`, with 10, 15 and 20 in that order. Numerals use digits. This narrows the inference to simple schema types. Languages, repeated templates and menus are dependent. The authors did not sample users or collect speech. No case-folded command string or tool name occurs in the public novel8 and novel10–35 panels. This check cannot exclude conceptual overlap or pretraining exposure.

## Paired interventions

Each original ten-tool menu contains the target T, its designated same-family rival R, a control pair U/V and three further intact pairs from the [context bank](../results/exp37/context.tsv). Each target uses all three control pairs of its arity in turn. Choose U randomly within the control pair and sample three background pairs without replacement from the remaining five. Shuffle the ten tools. Assign a different previously absent tool X to each context without replacement, matching the arity of T, R, U and V. All choices use one reproducible Python RNG per target, seeded with `replication37/<tool>`. The same menu is used for all three phrasings and both languages.

| Condition | Edit relative to original | Expected |
|---|---|---|
| original | none | T with exact typed arguments |
| control | replace U by X | T with exact typed arguments |
| rival | replace R by X | T with exact typed arguments |
| aligned | replace U by X and R by U | T with exact typed arguments |
| missing | replace T by X | no_call |

Rival and control both introduce the same tool and break exactly one designated pair. Aligned has the same tools as rival, with U and X transposed, so aligned and control differ in only one slot. Missing checks a separate trade-off when the requested action is unavailable. The same families supply background tools across requests, so uncertainty is conditional on this context bank.

## Analysis fixed before inference

The primary contrast is exact-call accuracy in rival minus control in percentage points, separately per language. Use the released scorer in `tools.check_release.score`. Average over all 18 cases per family, then take the unweighted mean of the 24 family deltas. Generate 10,000 paired resamples of 24 whole families with replacement using NumPy `default_rng(37).integers(24, size=(10000, 24))`. Report 2.5th and 97.5th percentiles. Use the same draws in both languages. These are descriptive intervals across the constructed families. The directional replication criterion is that both interval upper endpoints be below zero. This is a fixed-panel sensitivity check and carries no population-level error guarantee.

Report every arm including failures. Secondary summaries are family deltas and signs, losses and gains, the fraction of losses ending in explicit no_call, whether T still leads after a lost call, the position-aligned contrast, the two arity strata, control contexts, phrasing index, the original baseline and false calls on missing. Archive per-case model outputs with leading candidate and selector reason. This design cannot attribute the effect specifically to training, a learned component, lexical similarity or handcrafted features. A directional replication concerns this model and these constructions only.
