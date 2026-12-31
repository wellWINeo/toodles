"""Small learned word-span pointers for the frozen routing pipeline.

Training and model selection use MASSIVE train and dev only. The four
transfer intents and their target slot labels are excluded from both.
"""
import argparse
from collections import Counter, defaultdict
from functools import lru_cache
from hashlib import sha256
import json
from pathlib import Path
import re
import tarfile

import numpy as np

from toodles.corpus_audit import checked
from toodles.compact11 import stem
from toodles.data import LENGTH, words
from toodles.ground import ROOM
from toodles.values3 import candidates
from tools.check_release import fingerprint, read, score

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "results/exp41"
LANGS = ("en", "ru")
WIDTH = 8
MIN_MASS = 0.65
TASKS = {
    "play_game": ("game_name", "start a game", "game title", "запусти игру", "название игры"),
    "play_radio": ("radio_name", "play a radio station", "station name", "включи радиостанцию", "название радиостанции"),
    "cooking_recipe": ("food_type", "find a recipe", "dish", "найди рецепт", "блюдо"),
    "news_query": ("news_topic", "show news about a topic", "topic", "покажи новости по теме", "тема"),
}


def label(row, tokens):
    """One uniquely identifiable contiguous slot. End is inclusive here."""
    slots = re.findall(r"\[([^ :]+) : ([^\]]+)\]", row["annot_utt"])
    if len(slots) != 1 or len(tokens) > LENGTH:
        return None
    kind, raw = slots[0]
    value = words(raw)
    if not 0 < len(value) <= WIDTH or len(value) >= len(tokens):
        return None
    offsets = [i for i in range(len(tokens)) if tokens[i:i+len(value)] == value]
    if len(offsets) == 1:
        return kind, offsets[0], offsets[0] + len(value) - 1
    return None


@lru_cache(maxsize=1)
def splits():
    """Drop cross-split duplicate texts in either language, retain aligned test IDs."""
    from benchmarks.run38 import cases
    source = checked(ROOT / ".local/audit", "massive-1.1.tar.gz")
    rows = defaultdict(dict)
    seen = defaultdict(set)
    reserved = set()
    for lang in LANGS:
        for panel in ("natural", "validation", "holdout"):
            reserved.update((lang, tuple(words(r["text"]))) for r in cases(panel, lang))
    with tarfile.open(source, "r:gz") as archive:
        for locale in ("en-US", "ru-RU"):
            lang = locale[:2]
            for row in map(json.loads, archive.extractfile(f"1.1/data/{locale}.jsonl")):
                uid, split, intent = row["id"], row["partition"], row["intent"]
                tokens = words(row["utt"])
                seen[lang, tuple(tokens)].add(split)
                rows[uid][lang] = (split, intent, tokens, label(row, tokens))

    data = {s: {k: [] for k in LANGS} for s in ("train", "dev", "test")}
    kept = set()
    held_labels = {v[0] for v in TASKS.values()}
    for uid in sorted(rows, key=int):
        pair = rows[uid]
        split, intent, _, _ = pair["en"]
        if pair["ru"][:2] != (split, intent):
            raise ValueError(f"Unpaired labels for {uid}")
        keys = {(lang, tuple(pair[lang][2])) for lang in LANGS}
        if keys & reserved or keys & kept or any(len(seen[k]) > 1 for k in keys):
            continue
        labels = [r[3] for r in pair.values()]
        if any(v is None for v in labels) or labels[0][0] != labels[1][0]:
            continue
        kind = labels[0][0]
        if split == "test":
            if intent not in TASKS or kind != TASKS[intent][0]:
                continue
        elif intent in TASKS or kind in held_labels:
            continue
        kept.update(keys)
        for lang, (_, _, tokens, (_, start, end)) in pair.items():
            data[split][lang].append((uid, intent, tokens, start, end))
    return data


def vocab(rows):
    tokens = Counter(t for _, _, ts, _, _ in rows for t in ts)
    suffixes = Counter(t[-2:] for _, _, ts, _, _ in rows for t in ts if len(t) > 2)
    return [[t for t, n in freq.most_common(limit) if n >= 4]
            for freq, limit in ((tokens, 512), (suffixes, 128))]


def features(lexicon, tokens):
    """Sparse indices for the token, both neighbors, its ending and position."""
    token_ids, suffixes = lexicon
    idx = [1] + [token_ids.get(w, 0) for w in tokens] + [2]
    stride = len(token_ids) + 3
    suffix = stride * 3
    flags = suffix + len(suffixes) + 1
    return [[idx[i], idx[i+1]+stride, idx[i+2]+2*stride,
             suffix + (suffixes.get(w[-2:], 0) if len(w) > 2 else 0),
             flags + min(3, i), flags + 4 + min(3, len(tokens)-i-1),
             flags + 8 + int(w.isdecimal()), flags + 10 + min(8, len(w))]
            for i, w in enumerate(tokens)]


def _lexicon(tokens, endings):
    return ({t: i for i, t in enumerate(tokens, 3)}, {t: i for i, t in enumerate(endings, 1)})


def distribution(weights, x, lengths):
    """One categorical distribution over valid spans [i,j].

    Three linear scores per token, for start, end and inclusion. Prefix
    sums make scoring the interior of a candidate constant-time.
    """
    s = weights[x].sum(axis=2)
    inclusive = s[:, :, 2].cumsum(axis=1)
    left = s[:, :, 0] - inclusive + s[:, :, 2]
    right = s[:, :, 1] + inclusive
    logits = left[:, :, None] + right[:, None, :]
    idx = np.arange(x.shape[1])
    width = idx[None, :] - idx[:, None] + 1
    valid = (width > 0) & (width <= WIDTH) & (idx < lengths[:, None])[:, None, :]
    logits[~valid] = -np.inf
    probs = np.exp(logits - logits.max(axis=(1, 2), keepdims=True))
    return probs / probs.sum(axis=(1, 2), keepdims=True)


def gradient(weights, x, lengths, starts, ends):
    d = distribution(weights, x, lengths)
    d[np.arange(len(d)), starts, ends] -= 1
    a, b = d.sum(axis=2), d.sum(axis=1)
    inside = (a - b).cumsum(axis=1) + b
    return np.column_stack([np.bincount(x.ravel(), weights=np.repeat(g.ravel(), x.shape[2]),
                                       minlength=len(weights)) for g in (a, b, inside)]) / len(d)


def _batch(rows, lexicon):
    lengths = np.array([len(row[2]) for row in rows])
    x = np.zeros((len(rows), lengths.max(), 8), dtype=np.int32)
    for i, (_, _, ts, _, _) in enumerate(rows):
        x[i, :len(ts)] = features(lexicon, ts)
    return x, lengths, np.array([r[3] for r in rows]), np.array([r[4] for r in rows])


def train(lang, train_rows, dev_rows):
    """Deterministic NumPy Adam. Keep the earliest highest dev span accuracy."""
    tokens, endings = vocab(train_rows)
    lexicon = _lexicon(tokens, endings)
    x, n, a, b = _batch(train_rows, lexicon)
    xd, nd, ad, bd = _batch(dev_rows, lexicon)
    size = 3 * (len(tokens)+3) + len(endings) + 1 + 19
    weights = np.zeros((size, 3))
    first, second = np.zeros_like(weights), np.zeros_like(weights)
    rng = np.random.default_rng(41)
    dev = []
    step = 0
    best = None
    for _ in range(16):
        order = rng.permutation(len(n))
        for start in range(0, len(n), 128):
            ids = order[start:start+128]
            g = gradient(weights, x[ids], n[ids], a[ids], b[ids]) + weights * 1e-4
            step += 1
            first = .9*first + .1*g
            second = .999*second + .001*g*g
            weights -= .06 * first / (1-.9**step) / (np.sqrt(second / (1-.999**step)) + 1e-8)
        probs = distribution(weights, xd, nd)
        pred = probs.reshape(len(nd), -1).argmax(axis=1)
        hits = int((pred == ad*xd.shape[1]+bd).sum())
        if not dev or hits > max(dev):
            best = weights.copy()
        dev.append(hits)
    scale = np.abs(best).max(axis=0).astype(np.float32) / 127
    codes = np.rint(best / scale).clip(-127, 127).astype(np.int8)
    path = OUT / f"{lang}.npz"
    np.savez_compressed(path, codes=codes, scales=scale, tokens=np.array(tokens), endings=np.array(endings))
    quantized = distribution(codes*scale, xd, nd)
    pred = quantized.reshape(len(nd), -1).argmax(axis=1)
    return dict(train=len(n), dev=len(nd), dev_hits=dev, epoch=dev.index(max(dev))+1,
                int8_dev_hits=int((pred == ad*xd.shape[1]+bd).sum()), weights=int(codes.size),
                bytes=path.stat().st_size, sha256=sha256(path.read_bytes()).hexdigest())


class Pointer:
    def __init__(self, lang):
        self.lang = lang
        with np.load(OUT / f"{lang}.npz", allow_pickle=False) as archive:
            self.lexicon = _lexicon(archive["tokens"].tolist(), archive["endings"].tolist())
            self.weights = archive["codes"] * archive["scales"]

    def locate(self, text):
        ts = words(text)
        if not 1 <= len(ts) <= LENGTH:
            raise ValueError("Expected 1–24 tokens")
        x = np.array([features(self.lexicon, ts)], np.int32)
        probs = distribution(self.weights, x, np.array([len(ts)]))[0]
        i, j = divmod(int(probs.argmax()), len(ts))
        return i, j, float(probs[i, j])

    def refine(self, pred, tools, text, policy="guard"):
        """Keep routing, refusals, incomplete status and non-string fields frozen."""
        if policy not in ("replace", "guard", "schema"):
            raise ValueError(f"Unknown policy {policy}")
        if pred.get("status") != "call":
            return pred
        tool = next(t for t in tools if t["name"] == pred["tool"])
        props = tool["parameters"]["properties"]
        fields = [(k, p) for k, p in props.items() if p["type"] == "string"]
        if len(fields) != 1:
            return pred
        key, prop = fields[0]
        if key not in pred["arguments"] or not 1 <= len(words(text)) <= LENGTH:
            return pred
        a, b, mass = self.locate(text)
        span = words(text)[a:b+1]
        prior = words(pred["arguments"][key])
        if policy != "replace" and (mass < MIN_MASS or len(span) == len(prior)
                                     or not set(span).intersection(prior)):
            return pred
        if policy == "schema":
            # Exploratory after reviewing the first run's regression errors.
            if len(props) != 1 or len(prior) != 1:
                return pred
            desc = tool["description"] + " " + prop["description"]
            used = {stem(w, self.lang) for w in words(desc)}
            if any(w != prior[0] and stem(w, self.lang) in used for w in span):
                return pred
        value = " ".join(span)
        if len(span) == 1 and ROOM.search(prop["description"].lower()):
            value = next((v for _, op, v in candidates(span, self.lang) if op == "room"), value)
        return dict(pred, arguments=dict(pred["arguments"], **{key: value}))


def train_all():
    OUT.mkdir(exist_ok=True)
    data = splits()
    report = {}
    for lang in LANGS:
        report[lang] = train(lang, data["train"][lang], data["dev"][lang])
        report[lang]["split_sha256"] = {s: fingerprint(v[lang]) for s, v in data.items()}
        print(lang, report[lang], flush=True)
    (OUT / "training.json").write_text(json.dumps(report, indent=2)+"\n")


def transfer(lang):
    """Support and removal pairs. Keep competing tasks and the demo menu fixed."""
    from benchmarks.run38 import MENU
    menu = MENU[lang].copy()
    names = {}
    for i, (intent, fields) in enumerate(TASKS.items()):
        names[intent] = f"op{i}"
        desc, label_text = fields[1:3] if lang == "en" else fields[3:]
        props = {"x": dict(type="string", description=label_text)}
        menu.append(dict(name=names[intent], description=desc,
                         parameters=dict(type="object", required=["x"], properties=props)))
    for uid, intent, ts, a, b in splits()["test"][lang]:
        name = names[intent]
        value = " ".join(ts[a:b+1])
        entry = dict(text=" ".join(ts), group=intent)
        yield dict(entry, id=uid, tools=menu, expected=dict(status="call", tool=name, arguments=dict(x=value)))
        reduced = [t for t in menu if t["name"] != name]
        yield dict(entry, id=f"{uid}-removed", tools=reduced, expected={"status": "no_call"})


def baseline(panel, lang, rows):
    """Preserve old decisions using the indexed prediction logs where available."""
    if panel in ("transfer", "natural34"):
        from benchmarks.pair38 import Engine, FOLLOWUP, Frozen
        backbone = Frozen()
        engines = {v: Engine(v, frozen=backbone) for v in ("base", FOLLOWUP)}
        sessions = {}
        for case in rows:
            menu = case["tools"]
            key = fingerprint(menu)
            if key not in sessions:
                sessions[key] = {k: engine.open(lang, menu) for k, engine in engines.items()}
            yield {k: session.predict(case["text"]) for k, session in sessions[key].items()}
        return
    archive = read(ROOT / f"results/exp38/{panel}.json")[lang]
    if archive["inputs"] != fingerprint(rows):
        raise ValueError(f"{panel} inputs changed")
    if panel == "regression":
        if archive["summary"]["v39"]["changed"]:
            raise ValueError("Expected identical baseline and v39 predictions")
        for r in rows:
            yield dict(base=r["archived"], v39=r["archived"])
    else:
        for record, r in zip(archive["records"], rows, strict=True):
            if record["id"] != r["id"] or record["expected"] != r["expected"]:
                raise ValueError(f"Mismatched prediction for {r['id']}")
            yield {v: record["outputs"][v] for v in ("base", "v39")}


def evaluate(panel, lang):
    from benchmarks.run38 import cases
    if panel == "natural34":
        from benchmarks import natural34
        rows = natural34.cases(lang)
        reference = read(ROOT / f"results/exp34/natural-{lang}-32.json")
        if fingerprint(rows) != reference["input_hash"]:
            raise ValueError("Unexpected natural34 inputs")
        saved = {r["id"]: r["prediction"] for r in reference["results"]}
    else:
        rows = list(transfer(lang) if panel == "transfer" else cases(panel, lang))
    model = Pointer(lang)
    stats = defaultdict(Counter)
    changes, records = [], []
    for case, results in zip(rows, baseline(panel, lang, rows), strict=True):
        if panel == "natural34" and results["base"] != saved[case["id"]]:
            raise ValueError("Base prediction does not match the natural34 archive")
        expected = case["expected"]
        strings = [v for v in expected.get("arguments", {}).values() if type(v) is str]
        multi = len(strings) == 1 and len(strings[0].split()) > 1
        for variant in ("base", "v39"):
            for policy in ("guard", "replace", "schema"):
                mode = variant + "_" + policy
                results[mode] = model.refine(results[variant], case["tools"], case["text"], policy)
        marks = {k: score(case, v) for k, v in results.items()}
        for name, flags in marks.items():
            ref = name.split("_")[0]
            if flags["valid"] != marks[ref]["valid"] or flags["reject"] != marks[ref]["reject"]:
                raise AssertionError("Span changes must not affect refusal or schema validity")
            c = stats[name]
            c["positives" if flags["positive"] else "negatives"] += 1
            c["exact"] += flags["hit"]
            c["false"] += flags["false"]
            c["selected"] += (flags["positive"] and results[name].get("tool") == expected["tool"])
            c["multi"] += multi
            c["multi_exact"] += multi and flags["hit"]
            c["wins"] += flags["hit"] and not marks[ref]["hit"]
            c["losses"] += marks[ref]["hit"] and not flags["hit"]
            c["changed"] += fingerprint(results[name]) != fingerprint(results[ref])
        if panel in ("transfer", "natural34"):
            a, b, _ = model.locate(case["text"])
            if len(strings) == 1:
                hit = " ".join(words(case["text"])[a:b+1]) == strings[0]
                for k in (("all", case["group"]) if panel == "transfer" else ("all",)):
                    tally = stats["pointer_" + k]
                    tally["exact"] += hit
                    tally["positives"] += 1
                    tally["multi"] += multi
                    tally["multi_exact"] += multi and hit
            record = dict(id=case["id"], span=[a, b], base=results["base"])
            if results["v39"] != results["base"]:
                record["v39"] = results["v39"]
            records.append(record)
        for test in ("v39_guard", "v39_replace", "v39_schema"):
            if marks[test]["hit"] != marks["v39"]["hit"]:
                changes.append([case["id"], test, "gain" if marks[test]["hit"] else "loss"])
    return dict(inputs=fingerprint(rows), summary=dict(stats), changes=changes, outputs=records)


def evaluate_all(audit=False):
    from tools.check_release import verify_files
    verify_files()
    training = read(OUT / "training.json")
    results = {}
    for lang in LANGS:
        if sha256((OUT / f"{lang}.npz").read_bytes()).hexdigest() != training[lang]["sha256"]:
            raise ValueError("Unexpected pointer weights")
        for split, data in splits().items():
            if fingerprint(data[lang]) != training[lang]["split_sha256"][split]:
                raise ValueError(f"Stale {split} split")
        results[lang] = {}
        panels = ("natural34",) if audit else ("transfer", "natural", "validation", "regression")
        for panel in panels:
            report = results[lang][panel] = evaluate(panel, lang)
            print(lang, panel, {k: (v["exact"],v.get("wins"),v.get("losses"))
                               for k,v in report["summary"].items()}, flush=True)
    filename = "natural34.json" if audit else "summary.json"
    (OUT / filename).write_text(json.dumps(results, ensure_ascii=False, indent=2)+"\n")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("step", choices=("train", "evaluate", "audit"))
    args = parser.parse_args()
    if args.step == "train":
        train_all()
    else:
        evaluate_all(args.step == "audit")
