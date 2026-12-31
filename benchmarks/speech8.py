"""Replay a shared sequence of final English transcripts (no device actions)."""
from benchmarks.asr8 import samples, read, ROOT, OUT
from benchmarks.compare8 import runner, assess, metrics, save
from pathlib import Path
import hashlib


def run():
    report = read(OUT / "english.json")
    data = samples()
    transcripts = read(ROOT / "kroko-vad.json")
    bind, _ = runner("tact")
    predict = bind("en", report["tools"])
    results = {}
    for mode in ("reference", "kroko-vad"):
        table = {"tact": [], "toodles": []}
        for sample in report["records"][mode]:
            name = sample["key"]
            item = data[name]
            assert sample["uid"] == item["uid"] and sample["expected"] == item["expected"]
            text = item["reference"]
            if mode != "reference":
                assert sample["pcm"] == transcripts[name]["pcm"]
                text = transcripts[name]["text"]
            case = dict(tools=report["tools"], expected=item["expected"])
            for system, answer in (("tact",predict(text)), ("toodles",sample["predicted"])):
                table[system].append(dict(id=name, text_hash=hashlib.sha256(text.encode()).hexdigest(),
                                          prediction=answer, **assess(case,answer)))
        results[mode] = {}
        for system, rows in table.items():
            summary = metrics(rows)
            print(mode,system,summary,flush=True)
            results[mode][system] = dict(summary=summary,results=rows)
    save(Path("results/exp8/speech.json"), results)


if __name__ == "__main__":
    run()
