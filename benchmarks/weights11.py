"""Compare the stored argument decoder formats on previous text experiments only."""
import json
from pathlib import Path
from tempfile import TemporaryDirectory

import mlx.core as mx

from benchmarks import novel8, novel10
from toodles import corpus3
from toodles.data import words
from toodles.duration6 import normalize_duration
from toodles.evaluate5 import decode, load_net
from toodles.ground import resolve
from toodles.runtime import PACKAGE
from toodles.weights11 import BITS, DEFAULT, FILES, load_decoder

OUT = PACKAGE.parent / "exp11"


def export(lang, fmt, root):
    """Save only the argument model, its settings and the per-language vocabulary."""
    bits = BITS[fmt]
    src, dst = PACKAGE / lang, Path(root) / lang
    if dst.resolve() == src.resolve():
        raise ValueError("Refusing to overwrite the source decoder")
    original = json.loads((src / "train.json").read_text())
    meta = {k: original[k] for k in ("arch", "lang", "params", "width")}
    meta["format"] = fmt
    if bits < 16:
        meta["group_size"] = 32
    packed = {}
    for key, tensor in mx.load(str(src / "weights.safetensors")).items():
        if bits < 16 and tensor.ndim == 2:
            weight, scales, offsets = mx.quantize(tensor, group_size=meta["group_size"], bits=bits)
            packed[key] = weight
            packed[key + ".scales"] = scales.astype(mx.float16)
            packed[key + ".offsets"] = offsets.astype(mx.float16)
        else:
            packed[key] = tensor.astype(mx.float16)
    dst.mkdir(parents=True, exist_ok=True)
    mx.save_safetensors(str(dst / "weights.safetensors"), packed)
    (dst / "train.json").write_text(json.dumps(meta, indent=2) + "\n")
    vocab = json.loads((src / "vocab.json").read_text())
    (dst / "vocab.json").write_text(json.dumps(vocab, ensure_ascii=False, separators=(",", ":")) + "\n")


def splits(lang):
    for name, source in (("exp8", novel8), ("exp10", novel10)):
        yield name, [(r["id"], r["text"], r["tools"], r["expected"])
                     for r in source.cases(lang) if r["expected"]["status"] == "call"]
    yield "known", [(str(i), c.text, c.tools, c.labels[-1])
                    for i, c in enumerate(corpus3.dataset(lang)["test"]) if c.labels[-1]["status"] == "call"]


def predict(net, lang, rows):
    """Match the single-utterance path and constrain the chosen name, never the arguments."""
    predictions = []
    for _, text, tools, gold in rows:
        index = next(i for i, t in enumerate(tools) if t["name"] == gold["tool"])
        tokens = normalize_duration(words(text), lang)
        raw = decode(net, lang, [(tokens, tools, None)], [index + 1])[0]
        predictions.append((raw, resolve(tokens, lang, tools[index], raw)))
    return predictions


def compare(rows, before, after):
    # Compare canonical typed values, including status and missing fields.
    def key(obj):
        return json.dumps(obj, ensure_ascii=False, sort_keys=True)

    scores = {"n": len(rows), "with_fields": sum(bool(r[3]["arguments"]) for r in rows)}
    for j, stage in enumerate(("raw", "resolved")):
        changed, hits, hits_with_fields = [], 0, 0
        for row, base, result in zip(rows, before, after, strict=True):
            if key(result[j]) != key(base[j]):
                changed.append(dict(id=row[0], fp32=base[j], predicted=result[j]))
            if key(result[j]) == key(row[3]):
                hits += 1
                hits_with_fields += int(bool(row[3]["arguments"]))
        scores[stage] = dict(matches=len(rows) - len(changed), hits=hits,
                             hits_with_fields=hits_with_fields, changed=changed)
    return scores


def sizes(folder):
    files = {f: (folder / f).stat().st_size for f in FILES}
    return dict(files=files, total=sum(files.values()))


def evaluate(lang, refresh=False):
    base, _ = load_net(PACKAGE / lang)
    datasets = dict(splits(lang))
    baseline = {k: predict(base, lang, rows) for k, rows in datasets.items()}
    result = {"fp32": dict(**sizes(PACKAGE / lang), splits={
        k: compare(rows, baseline[k], baseline[k]) for k, rows in datasets.items()})}
    with TemporaryDirectory(prefix="weights-", dir=OUT) as tmp:
        for fmt in BITS:
            root = DEFAULT if fmt == "int8" else Path(tmp)
            if refresh or fmt != "int8" or not (root / lang / "train.json").exists():
                export(lang, fmt, root)
            net, meta, vocab = load_decoder(lang, root)
            assert meta["format"] == fmt and vocab == json.loads((PACKAGE / lang / "vocab.json").read_text())
            result[fmt] = dict(**sizes(root / lang), splits={})
            for k, rows in datasets.items():
                scores = compare(rows, baseline[k], predict(net, lang, rows))
                result[fmt]["splits"][k] = scores
                print(lang, fmt, k, scores["n"], scores["raw"]["matches"],
                      scores["resolved"]["matches"], scores["resolved"]["hits"], flush=True)
    return result


def report(info):
    def size(n):
        return f"{n:,}".replace(",", " ")

    def totals(fmt, stage, key):
        return sum((s[stage] if stage else s)[key] for model in info.values()
                   for s in model[fmt]["splits"].values())

    count = totals("fp32", None, "n")
    fields = totals("fp32", None, "with_fields")
    agreement = ", ".join(f"{fmt.upper()} — {totals(fmt, 'resolved', 'matches')}/{count}"
                          for fmt in BITS)
    sizes_table = []
    data_table = []
    for lang, formats in info.items():
        for fmt, data in formats.items():
            label = f"{lang.upper()} {fmt.upper()}"
            sizes_table.append(f"| {label} | {size(data['files']['weights.safetensors'])} "
                               f"| {size(data['total'])} |")
            for name, scores in data["splits"].items():
                n = scores["n"]
                raw, final = scores["raw"], scores["resolved"]
                data_table.append(f"| {label} | {name} | {raw['matches']}/{n} | {final['matches']}/{n} "
                                  f"| {final['hits']}/{n} | {final['hits_with_fields']}/{scores['with_fields']} |")
    sizes_text = "\n".join(sizes_table)
    data_text = "\n".join(data_table)
    return f"""# Хранение декодера аргументов

Отдельный пакет INT8 занимает **{size(info['en']['int8']['total'])} Б для EN** и **{size(info['ru']['int8']['total'])} Б для RU**. В сумму входят веса, конфигурация и словарь CTC. Маршрутизатор измеряется отдельно.

Совпадение итоговых ответов с FP32 на обоих языках составило {agreement}. Из {count} вызовов {fields} требовали заполнения аргументов. Совпадение с FP32 включает и случаи, где исходная модель ошиблась.

| Модель | Файл весов, Б | Пакет декодера, Б |
|---|---:|---:|
{sizes_text}

Исходная модель использует FP32. В версии FP16 округлены все веса. В INT8 и INT4 матрицы разбиты на группы по 32 значения, каждая группа хранит масштаб и смещение в FP16. Одномерные тензоры остаются в FP16. Для всех вариантов загрузчик восстанавливает FP32 перед вычислениями. Уменьшение размера файлов не означает такого же уменьшения рабочей памяти.

## Проверка на прежних данных

Каждая строка с ожидаемым вызовом обработана по отдельности. Правильное имя заранее задано. В первых двух столбцах результатов учитывается совпадение с FP32 до и после [проверки значений](../../toodles/ground.py). В последних двух — точное совпадение с разметкой после проверки для всех вызовов и отдельно для действий с параметрами. Статус, типы и все значения должны совпасть. В выборке known использованы вызовы из [теста знакомых действий](../../toodles/corpus3.py).

| Модель | Набор | FP32 до проверки | FP32 после | Верно | Верно с параметрами |
|---|---|---:|---:|---:|---:|
{data_text}

[Загрузчик](../../toodles/weights11.py) возвращает `net, meta, vocab = load_decoder(lang)`. Для воспроизведения запустите `.venv/bin/python -m benchmarks.weights11 --refresh`. Команда обновляет только три файла декодера в каждом языковом каталоге compact11 и отчёты. Варианты FP16 и INT4 загружаются из временных файлов. [Измерения и расхождения](weights.json)
"""


if __name__ == "__main__":
    import argparse
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--refresh", action="store_true", help="Re-export the installed compact INT8 decoders")
    args = parser.parse_args()
    OUT.mkdir(parents=True, exist_ok=True)
    results = {lang: evaluate(lang, args.refresh) for lang in ("en", "ru")}
    (OUT / "weights.json").write_text(json.dumps(results, ensure_ascii=False, indent=2) + "\n")
    (OUT / "weights.md").write_text(report(results))
