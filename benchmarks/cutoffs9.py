"""Exploratory leave-one-action-pair-out rejection threshold diagnostic."""
from collections import defaultdict
from copy import copy
import json
import numpy as np

from benchmarks.ablation9 import ARMS, OUT, SUPPORT, AugmentedSelector, Forced, filter_support
from benchmarks.compare8 import inputs, assess, metrics, save
from benchmarks.novel8 import catalog
from toodles.data import words
from toodles.runtime import routing_text


def cutoff(negatives, fraction=.05):
    # Only valid calls can turn into a false complete proposal.
    limit = int(len(negatives)*fraction)
    scores = sorted((r["score"] for r in negatives if r["valid"]), reverse=True)
    return float(np.nextafter(scores[limit], np.inf)) if len(scores) > limit else None


def apply_cutoff(rows, threshold):
    no = dict(positive=False, hit=False, strict=False, selected=False, attempt=False,
              false=False, valid=False, reject=True, incomplete=False, multiple=False,
              foreign=False, invalid=False)
    return [r if r["score"] is not None and (threshold is None or r["score"] >= threshold)
            else {**no, "positive":r["positive"]} for r in rows]


def folds(rows):
    results = []
    combined = []
    for i in range(6):
        reference = [r for r in rows if r["fold"] != i and not r["positive"]]
        group = [r for r in rows if r["fold"] == i]
        assert len(reference)==140 and len(group)==44
        threshold = cutoff(reference)
        prior = metrics(apply_cutoff(reference,threshold))
        assert prior["neg_false"] <= 7
        outcomes = apply_cutoff(group,threshold)
        combined.extend(outcomes)
        results.append(dict(fold=i, threshold=threshold, calibration_false=prior["neg_false"],
                            **metrics(outcomes)))
    return dict(pooled=metrics(combined), folds=results, ungated=metrics(rows))


def run(engine, nli, lang):
    data = inputs("novel_"+lang)
    names = [t["name"] for t in catalog(lang)]
    groups = defaultdict(list)
    for row in data:
        groups[tuple(t["name"] for t in row["tools"])].append(row)
    index,_ = filter_support(lang, data, json.loads(SUPPORT.read_text())[lang])
    records = defaultdict(list)
    fixed = {arm:{r["id"]:r["prediction"] for r in json.loads((OUT/f"{lang}-{arm}.json").read_text())}
             for arm in ARMS}
    for batch in groups.values():
        session = engine.open(lang,batch[0]["tools"])
        threshold = session.selector.model["thresholds"][session.method]
        routers = {a:AugmentedSelector(session.selector,a,nli,index) for a in ARMS}
        for row in batch:
            phrase = routing_text(words(row["text"]),lang)
            predictions = {}
            for arm, router in routers.items():
                scores = router.rank(phrase,session.method)
                best = int(np.argmax(scores))
                score = float(scores[best]) if np.isfinite(scores[best]) else None
                if score is not None:
                    if best not in predictions:
                        forced = copy(session)
                        forced.selector = Forced(best+1)
                        predictions[best] = forced.predict(row["text"])
                    got = predictions[best]
                else:
                    got = {"status":"no_call"}
                replay = got if score is not None and score >= threshold else {"status":"no_call"}
                if fixed[arm][row["id"]] != replay:
                    raise ValueError(f"Fixed run differs: {row['id']}, {arm}")
                records[arm].append(dict(id=row["id"], fold=names.index(row["target"])//2,
                                         score=score, **assess(row,got)))
    summary = {k:folds(records[k]) for k in ARMS}
    save(OUT/f"{lang}-cv.json", summary)
    for k,item in summary.items():
        s = item["pooled"]
        print(lang,k,s["hits"],s["neg_false"],"ungated",item["ungated"]["hits"],flush=True)


if __name__ == "__main__":
    from toodles.runtime import Engine
    from toodles.nli6 import NLI
    engine = Engine(normalize_timers=True)
    nli = NLI()
    for lang in ("ru", "en"):
        run(engine, nli, lang)
