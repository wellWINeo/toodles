"""Oracle-name diagnostics on old data, no routing or new test cases."""
import json
from pathlib import Path

from benchmarks import novel8, novel10
from toodles import corpus3, real4
from toodles.copy11 import repair
from toodles.data import words
from toodles.duration6 import normalize_duration
from toodles.evaluate5 import decode
from toodles.ground import resolve, ROOM
from toodles.weights11 import load_decoder

OUT = Path("results/exp11")


def datasets(lang):
    for name, source in (("exp8", novel8), ("exp10", novel10)):
        yield name, [(r["text"], r["tools"], r["expected"])
                     for r in source.cases(lang) if r["expected"]["status"] == "call"]
    for name, data in (("known",corpus3.dataset(lang)["test"]), ("massive_dev",real4.dataset(lang)["dev"])):
        yield name, [(r.text, r.tools, r.labels[-1]) for r in data if r.labels[-1]["status"] == "call"]


def measure(lang, net, dataset):
    rows = []
    for text, tools, label in dataset:
        tool = next(t for t in tools if t["name"]==label["tool"])
        rows.append((normalize_duration(words(text),lang), [tool], None))
    raw = decode(net,lang,rows,[1] * len(rows))
    changes = []
    before = after = eligible = eligible_hits = 0
    for (tokens, (tool,), _), (_, _, gold), pred in zip(rows, dataset, raw, strict=True):
        base = resolve(tokens, lang, tool, pred)
        fixed = repair(tokens, lang, tool, base)
        strings = [s for s in tool["parameters"]["properties"].values() if s["type"]=="string"]
        if len(strings)==1 and not ROOM.search(strings[0]["description"].lower()):
            eligible += 1
            eligible_hits += base==gold
        before += base==gold
        after += fixed==gold
        if fixed != base:
            changes.append(dict(text=" ".join(tokens), old=base, new=fixed, expected=gold))
    return dict(n=len(dataset), before=before, after=after, eligible=eligible,
                eligible_before=eligible_hits, eligible_after=eligible_hits+after-before,
                gained=sum(x["new"]==x["expected"] for x in changes),
                lost=sum(x["old"]==x["expected"] for x in changes), changes=changes)


if __name__=="__main__":
    result = {}
    for lang in ("en", "ru"):
        net, _, _ = load_decoder(lang)
        result[lang] = {}
        for name, dataset in datasets(lang):
            stats = measure(lang, net, dataset)
            result[lang][name] = stats
            print(lang,name,{k:v for k,v in stats.items() if k!="changes"}, flush=True)
            for x in stats["changes"]:
                if x["expected"]!=x["new"]:
                    print("changed wrongly", x["text"],x["old"]["arguments"],x["new"]["arguments"],flush=True)
    (OUT/"copy.json").write_text(json.dumps(result,ensure_ascii=False,indent=2)+"\n")
    lines = ["# Копирование одного слова из команды", "",
             "Имя функции заранее известно. Сравнение использует тот же декодер INT8 и одинаковую проверку значений. "
             "Копирование применяется после проверки только для единственного строкового поля, кроме комнаты. "
             "Учитываются слова вокруг кандидата и описания полей. Самоисправления и неоднозначные варианты пропускаются.", "",
             "| Язык | Набор | До | После | Исправлено | Потеряно | С одним строковым полем до и после |",
             "|---|---|---:|---:|---:|---:|---:|"]
    for lang, sets in result.items():
        for key, s in sets.items():
            n = s["n"]
            lines.append(f"| {lang.upper()} | {key} | {s['before']}/{n} | {s['after']}/{n} | "
                         f"{s['gained']} | {s['lost']} | {s['eligible_before']} → {s['eligible_after']} из {s['eligible']} |")
    lines += ["", "Наборы использовались при разработке. Метрика отражает точность аргументов при правильном "
              "имени функции. Влияние на ложные вызовы здесь не измерялось. Дополнительных весов нет.",
              "", "[Правило](../../toodles/copy11.py) · [Измерения](copy.json) · [Код](../../benchmarks/copy11.py)"]
    (OUT / "copy.md").write_text("\n".join(lines)+"\n")
