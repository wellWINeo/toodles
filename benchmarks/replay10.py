"""Secondary paired comparison on English SLURP using shared final text."""
import hashlib
from pathlib import Path

from benchmarks.asr8 import read,samples
from benchmarks.compare8 import assess, metrics, runner, save
from benchmarks.giga10 import OUT, CACHE
from benchmarks.validate10 import ROOT,load
from toodles.runtime import default_tools


def inputs():
    source = samples()
    first = read(CACHE/"640.json")
    for group, rows in (("initial-giga",read(OUT/"giga.json")["640-raw"]["rows"]),
                        ("initial-gold",read(Path("results/asr8/english.json"))["records"]["reference"])):
        for row in rows:
            key = row["key"]
            if group.endswith("gold"):
                text = source[key]["reference"]
            else:
                text = first[key]["raw"]["text"]
                assert hashlib.sha256(text.encode()).hexdigest()==row["text_hash"]
            yield group,row,text
    data = read(OUT/"confirm.json")["records"]
    ref = {r["uid"]:r["text"] for r in load()}
    for mode in ("kroko","giga","gold"):
        transcripts = read(ROOT/f"{mode}.json") if mode!="gold" else {}
        for row in data[mode]:
            text = ref[row["uid"]]
            if mode!="gold":
                packet = transcripts[str(row["uid"])]
                assert packet["pcm"]==row["pcm"]
                text = packet["text"]
            yield "confirm-"+mode,row,text


def run():
    bind,_ = runner("tact")
    tools = default_tools("en")
    predict = bind("en",tools)
    report = {}
    for group,row,text in inputs():
        data = report.setdefault(group,dict(tact=[],toodles=[]))
        expected = dict(tools=tools,expected=row["expected"])
        for name,value in (("tact",predict(text)),("toodles",row["predicted"])):
            data[name].append(dict(uid=row["uid"],prediction=value,
                                   text_hash=hashlib.sha256(text.encode()).hexdigest(), **assess(expected,value)))
    for group,data in report.items():
        stats = {k:metrics(v) for k,v in data.items()}
        data["summary"] = stats
        print(group,[(k,r["hits"],r["neg_false"],r["neg_reject"]) for k,r in stats.items()])
    save(OUT/"replay.json",report)


if __name__=="__main__":
    run()
