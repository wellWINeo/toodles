"""Exploratory comparison on the same admitted input IDs, with a field-decoder swap."""
from collections import defaultdict
from copy import copy
from benchmarks.ablation9 import Forced
from benchmarks.compare8 import assess,save
from benchmarks.gate10 import summarize
from benchmarks.novel10 import cases
from benchmarks.report9 import map_rows,read
from benchmarks.tact10 import fingerprint,OUT
from toodles.runtime import Engine

NO = {"status":"no_call"}


def run():
    data = cases("en")
    inputs = read(OUT/"tact-en.json")
    assert fingerprint(data)==inputs["input_hash"]
    tact = map_rows(inputs["results"])
    systems = {k:map_rows(read(OUT/f"en-{k}.json")) for k in ("base","F","FN","F-cal","base-open")}
    engine = Engine(normalize_timers=True)
    by_catalog = defaultdict(list)
    for row in data:
        by_catalog[fingerprint(row["tools"])].append(row)
    results = defaultdict(list)
    for batch in by_catalog.values():
        tools = batch[0]["tools"]
        names = [t["name"] for t in tools]
        decoder = engine.open("en",tools)
        for row in batch:
            key = row["id"]
            original = tact[key]["prediction"]
            swapped = NO
            if original["status"]=="call" and original["tool"] in names:
                forced = copy(decoder)
                forced.selector = Forced(names.index(original["tool"])+1)
                swapped = forced.predict(row["text"])
            results[key] = swapped
    arms = {}
    for gate,table in systems.items():
        scores = defaultdict(list)
        for row in data:
            key = row["id"]
            allow = table[key]["attempt"]
            for system,pred in (("toodles",table[key]["prediction"]),("tact",tact[key]["prediction"]),
                                ("tact_name_toodles_fields",results[key])):
                got = pred if allow else NO
                scores[system].append(dict(id=key,group=row["group"],**assess(row,got)))
        arms[gate] = {k:summarize(v) for k,v in scores.items()}
        print(gate,{k:(s["hits"],s["neg_false"]) for k,s in arms[gate].items()})
    rows = [dict(id=r["id"],group=r["group"],prediction=results[r["id"]],
                 **assess(r,results[r["id"]])) for r in data]
    stats = summarize(rows)
    print("TACT name, Toodles fields",stats["hits"],stats["neg_false"])
    save(OUT/"swap.json",dict(masked=arms,unmasked=stats,predictions=rows))


if __name__=="__main__":
    run()
