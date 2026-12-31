# How well does Compact 32 handle new tools?

Compact 32 often declines a command when the right tool is missing. It also declines many commands it could execute. On four synthetic catalogs, **6.03% of English negatives and 6.25% of Russian negatives produced a valid call**. Both rates exceed the 5% target.

## What we measured

The [experiment 32 protocol](protocol32.md) fixed the `strict` configuration before evaluation. We tested the same weights on catalogs 32–35, with 64 new functions grouped into 32 pairs of related actions. Each request includes a transcript and ten localized tool schemas. The model receives no demonstrations or conversation history. The tests cover text input and exclude speech recognition, endpoint detection and demo-specific preprocessing.

Each language has 896 distinct commands. We ran 512 supported commands twice, replacing the requested tool on the second run. Another 256 commands ask for a similar but unavailable action, 64 cancel a request and 64 prohibit one. This gives 1,408 decisions per language. The two languages share scenarios.

The [scorer](../benchmarks/compare8.py) checks the function and every argument, including types. It normalizes case and whitespace in string values. A false call means at least one schema-valid proposal when the expected response was `no_call`. Incomplete or invalid outputs earn no credit for abstaining. A correct pair requires both an exact call and an explicit `no_call` on the same text after removing the requested tool.

| Language | System | Exact / 512 ↑ | False / 896 ↓ | Correct pairs / 512 ↑ |
|---|---|---:|---:|---:|
| English | Compact 15 | 197 (38.5%) | 93 (10.38%) | 184 |
| English | Compact 32 | 225 (43.9%) | 54 (6.03%) | 220 |
| English | [TACT](https://huggingface.co/Glimmer-X/TACT-tiny-function-calling-model) | 219 (42.8%) | 816 (91.07%) | 3 |
| Russian | Compact 15 | 239 (46.7%) | 111 (12.39%) | 221 |
| Russian | Compact 32 | 266 (52.0%) | 56 (6.25%) | 253 |

The [paired results](../results/exp34/repeat.json) show an English exact-call difference of +1.17 percentage points for Compact 32 versus TACT. Resampling whole action pairs gives a 95% bootstrap interval of −9.18 to +10.74 points. The comparison leaves the accuracy ranking open. TACT selected the right tool more often (298 versus 254) and explicitly declined only 12 supported requests, compared with 232 for Compact 32.

Both systems saw the same JSON. TACT ran in English with its [original serializer](https://github.com/Glimmer-X/TACT-tiny-function-calling-model/blob/194f93902d60180a5ff8990407bc165dcbac7a5b/tact/text.py), which omits argument descriptions, and without an added refusal classifier. The comparison measures complete systems. It cannot isolate the effect of architecture, training data or refusal calibration.

## Where failures concentrate

| Reason to abstain | Compact 32 EN false calls | Compact 32 RU false calls |
|---|---:|---:|
| Requested tool removed | 15/512 | 14/512 |
| Similar action unsupported | 37/256 | 41/256 |
| Cancellation | 2/64 | 1/64 |
| Prohibition | 0/64 | 0/64 |

There were also 44 wrong but schema-valid calls on supported English commands and 42 in Russian. On this particular mix, 225/323 English proposals and 266/364 Russian proposals were correct. Those fractions will change with the mix of requests.

Catalogs 34–35 alone yielded 21/448 false calls in each language (4.69%). On catalogs 32–33 the counts were 33/448 in English and 35/448 in Russian. Results on 34–35 influenced which version we released. The combined figures describe these tests and cannot guarantee a deployment error rate.

## Natural commands

We manually selected previously unused [MASSIVE 1.1 test utterances](../results/exp34/natural-dataset.md) and defined 16 new tools, argument mappings and refusal labels. This project-specific test uses 64 supported commands, their 64 missing-tool counterparts and 64 similar unsupported commands per language.

| Language | System | Exact / 64 ↑ | False / 128 ↓ | Correct pairs / 64 ↑ |
|---|---|---:|---:|---:|
| English | Compact 32 | 19 | 4 | 19 |
| English | TACT | 28 | 83 | 2 |
| Russian | Compact 32 | 7 | 3 | 7 |
| Russian | Compact 15 | 9 | 7 | 9 |

Some requests required multiword strings, beyond the intended argument format. Even with perfect arguments, the [observed tool choices](../results/exp34/natural.md) would cap exact calls at 20/64 in English and 8/64 in Russian. Choosing when to act remains a major limitation.

## What happens when another tool changes?

In an [exploratory follow-up](../benchmarks/review36.py), we kept the command, target schema and menu size fixed. For each supported command, we replaced either its paired competitor or another tool with the same previously absent function. For example, an address lookup for a pharmacy succeeded until we replaced the tool for looking up its phone number.

| Condition | EN exact / 512 | RU exact / 512 |
|---|---:|---:|
| Original menu | 225 | 266 |
| Replace another tool | 225 | 266 |
| Replace the paired competitor | 121 | 84 |

The [paired analysis](../results/exp36/review.json) found losses of 20.31 percentage points in English and 35.55 in Russian relative to replacing another tool. Every lost exact call became `no_call`. A few other responses improved. The model may have learned that seeing two related actions signals an available tool. This hypothesis needs independent testing. The follow-up reused the original positive commands, tested one replacement per command and was designed after inspecting errors.
