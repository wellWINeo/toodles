"""Fixed 2x2x2 experiment. No retraining, threshold search or changes to the demo."""
from collections import defaultdict
from copy import copy
import json
from pathlib import Path
import random
import time

import numpy as np

from benchmarks.compare8 import STORE, assess, digest, inputs, metrics, percentiles, save
from toodles.data import words

OUT = Path("results/exp9")
SUPPORT = Path("benchmarks/support8.json")
ARMS = ("base","F","N","R","FN","FR","NR","FNR")


def filter_support(lang, rows, support):
    """Deduplicate before fitting any test-time index, including cleaned intents."""
    from toodles.typed4 import intent

    def forms(s):
        return {" ".join(words(s)), intent(s,lang)} - {""}

    seen = set().union(*(forms(r["text"]) for r in rows))
    result, dropped = {}, []
    for name, examples in support.items():
        result[name] = {}
        for polarity, texts in examples.items():
            items = []
            for t in texts:
                if forms(t) & seen:
                    dropped.append([name, polarity, t])
                else:
                    # Even when a support phrase starts with a negation it
                    # describes a semantic neighbor. Do not veto its embedding.
                    items.append(" ".join(words(t)))
            if not items:
                raise ValueError(f"No support for {name}/{polarity}")
            result[name][polarity] = items
    return result, dropped


def scores(base, cutoff, pos=None, neg=None, rerank=None):
    """No label access. All arrays follow the current catalog order."""
    out = np.array(base, dtype=float, copy=True)
    enabled = np.isfinite(out)
    if pos is not None:
        mask = enabled & (pos >= .55)
        out[mask] = np.maximum(out[mask], cutoff + 16*(pos[mask]-.76))
    if neg is not None:
        out -= np.clip(20*(neg-.64),0,6)
    if rerank is not None and enabled.any():
        top = np.argsort(-out, kind="stable")[:min(3,int(enabled.sum()))]
        logits = rerank(top)
        changes = np.clip(.65*(logits[:,0]-logits[:,2]),-3,3)
        new = np.full_like(out,-np.inf)
        new[top] = out[top]+changes
        return new
    return out


class AugmentedSelector:
    """A drop-in test-time selector. Does not receive labels, IDs or absent tools."""
    def __init__(self, base, arm, nli, support):
        self.base = base
        self.nli = nli if "R" in arm else None
        self.bank = {}
        for flag, kind in (("F","positive"),("N","negative")):
            if flag in arm:
                lists = [support[name][kind] for name in base.names]
                cached = base.encoder.encode([x for seq in lists for x in seq])
                ids = np.cumsum([0]+[len(seq) for seq in lists[:-1]])
                self.bank[flag] = (np.stack([v for v,_ in cached]), ids)

    def rank(self, text, method):
        from toodles.typed4 import intent
        from toodles.route5 import prefix, variants
        base = self.base
        lang = base.model["lang"]
        q = intent(text,lang)
        if not q:
            return np.full(len(base.names), -np.inf)
        vals = list(dict.fromkeys([q, prefix(q,lang)]))
        enc = {**base.cache, **dict(zip(vals,base.encoder.encode(vals),strict=True))}
        vec = enc[q][0]
        prior = base.index.closest([vec])[0]
        original = variants(q,base.desc,enc,base.model,prior)[method]
        threshold = base.model["thresholds"][method]
        neighbor = {flag:np.maximum.reduceat(matrix @ vec,ids) for flag,(matrix,ids) in self.bank.items()}
        def rerank(indices):
            return self.nli.predict([(q, base.desc[i][0]) for i in indices])
        return scores(original, threshold, neighbor.get("F"), neighbor.get("N"),
                      rerank if self.nli else None)

    def select(self, text, method, *, trace=None):
        from toodles.router4 import decision
        return decision(self.rank(text, method), self.base.model["thresholds"][method])


class Forced:
    def __init__(self, position):
        self.position = position

    def select(self, *args, **kwargs):
        return self.position


def experiment(engine, nli, lang):
    name = "novel_"+lang
    rows = inputs(name)
    source = json.loads(SUPPORT.read_text())[lang]
    clean, excluded = filter_support(lang, rows, source)
    print(lang,"excluded:",excluded,flush=True)
    grouped = defaultdict(list)
    for row in rows:
        grouped[tuple(t["name"] for t in row["tools"])].append(row)
    data = {arm:[] for arm in (*ARMS, "oracle")}
    prep = defaultdict(list)
    order = random.Random(1903)
    for i, batch in enumerate(grouped.values()):
        tools = batch[0]["tools"]
        assert all(r["tools"]==tools for r in batch)
        tick = time.perf_counter()
        base = engine.open(lang,tools)
        base_time = (time.perf_counter()-tick)*1e3
        prep["base"].append(base_time)
        models = {"base":base}
        for arm in ARMS[1:]:
            model = copy(base)
            tick = time.perf_counter()
            model.selector = AugmentedSelector(base.selector,arm,nli,clean)
            prep[arm].append(base_time + (time.perf_counter()-tick)*1e3)
            models[arm] = model
        if not i:
            for model in models.values():
                for r in batch[:3]:
                    model.predict(r["text"])
        for row in batch:
            selected = list(ARMS)
            order.shuffle(selected)
            if row["group"] == "call":
                oracle = copy(base)
                oracle.selector = Forced(base.selector.names.index(row["expected"]["tool"])+1)
                models["oracle"] = oracle
                selected.append("oracle")
            for arm in selected:
                tick = time.perf_counter()
                got = models[arm].predict(row["text"])
                elapsed = (time.perf_counter()-tick)*1e3
                data[arm].append(dict(id=row["id"], target=row["target"], group=row["group"],
                                      ms=round(elapsed,4), prediction=got, **assess(row,got)))
        if (i+1)%10 == 0:
            print(lang,i+1,"/",len(grouped),flush=True)
    base_path = Path("results/exp8")/f"toodles-{name}.json"
    expected = {r["id"]:r["prediction"] for r in json.loads(base_path.read_text())["results"]}
    differences = [r["id"] for r in data["base"] if r["prediction"] != expected[r["id"]]]
    report = dict(support_sha256=digest(SUPPORT), removed=excluded,
                  input_sha256=digest(STORE/(name+".json")), replay_differences=differences,
                  threshold=base.selector.model["thresholds"][base.method],
                  nli_fp16_bytes=nli.bytes, stats={})
    for arm, records in data.items():
        stats = metrics(records)
        stats.update(query_ms=percentiles([r["ms"] for r in records]),
                     bind_ms=percentiles(prep[arm]) if arm != "oracle" else None,
                     group={g:metrics([r for r in records if r["group"]==g])
                            for g in sorted({r["group"] for r in records})})
        report["stats"][arm] = stats
        save(OUT/f"{lang}-{arm}.json",records)
        print(lang,arm,stats["hits"],stats["selected"],stats["neg_false"],stats["query_ms"],flush=True)
    save(OUT/f"{lang}.json",report)


if __name__ == "__main__":
    from toodles.nli6 import NLI
    from toodles.runtime import Engine
    net = Engine(normalize_timers=True)
    reranker = NLI()
    for lang in ("ru", "en"):
        experiment(net, reranker, lang)
