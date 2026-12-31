"""Build and compare a separate MiniLM Q4 bundle for Toodles-normalized RU/EN text."""
import json
from pathlib import Path
import re

import mlx.core as mx
import numpy as np

from benchmarks.novel10 import cases, catalog
from toodles.data import words
from toodles.route5 import prefix
from toodles.runtime import Engine, PACKAGE, SEMANTIC, routing_text
from toodles.typed4 import describe, intent

ROOT = Path(__file__).resolve().parents[1]
DEST = ROOT / ".local/prune10"
OUT = ROOT / "results/exp10"
EMBED = "embeddings.word_embeddings.weight"
ALPHABET = re.compile("[а-яa-z0-9▁]+")
FILES = ("encoder.json", "tokenizer.json", "quantized.safetensors")


def read(path):
    return json.loads(path.read_bytes())


def export():
    assert DEST.resolve() != SEMANTIC.resolve()
    DEST.mkdir(parents=True, exist_ok=True)
    spec = read(SEMANTIC / "encoder.json")
    tok = read(SEMANTIC / "tokenizer.json")
    vocab = tok["model"]["vocab"]
    assert tok["model"]["type"] == "Unigram" and spec["bits"] == 4
    special = {s["id"] for s in tok["added_tokens"]}
    # The retained row order is the new-ID -> old-ID translation table.
    keep = [i for i, (text, _) in enumerate(vocab) if i in special or ALPHABET.fullmatch(text)]
    remap = {old: new for new, old in enumerate(keep)}
    tok["model"]["vocab"] = [vocab[i] for i in keep]
    for s in tok["added_tokens"]:
        s["id"] = remap[s["id"]]
    tok["model"]["unk_id"] = remap[tok["model"]["unk_id"]]
    for s in tok["post_processor"]["special_tokens"].values():
        s["ids"] = [remap[i] for i in s["ids"]]
    (DEST / FILES[1]).write_text(json.dumps(tok, ensure_ascii=False, separators=(",", ":")), encoding="utf-8")

    original = mx.load(str(SEMANTIC / FILES[2]))
    updated = original.copy()
    rows = original[EMBED + "#0"].shape[0]
    width = original["embeddings.position_embeddings.weight"].shape[1]
    ids = mx.array(keep, dtype=mx.int32)
    for k in range(3):  # packed weights, group scales and offsets
        key = f"{EMBED}#{k}"
        assert original[key].shape[0] == rows
        updated[key] = original[key][ids]
    mx.save_safetensors(str(DEST / FILES[2]), updated)
    spec["params"] -= (rows - len(keep)) * width
    spec["bytes"] = sum(x.nbytes for x in updated.values())
    (DEST / FILES[0]).write_text(json.dumps(spec, indent=2) + "\n")

    reloaded = mx.load(str(DEST / FILES[2]))
    assert original.keys() == reloaded.keys()
    for key, old in original.items():
        arr = np.asarray(old)
        expected = arr[keep] if key.startswith(EMBED + "#") else arr
        assert np.array_equal(expected.view(np.uint8), np.asarray(reloaded[key]).view(np.uint8)), key
    return keep, rows, [vocab[i][0] for i in keep if i not in special]


def inputs(lang, data):
    texts = set()
    for row in data:
        raw = routing_text(words(row["text"]), lang)
        q = intent(raw, lang)
        texts.update((raw, q, prefix(q, lang)))
    for tool in catalog(lang):
        texts.update(describe(tool)[:2])
    for bank in read(ROOT / "benchmarks/support10.json")[lang].values():
        texts.update(" ".join(words(s)) for group in bank.values() for s in group)
    return texts - {""}


def token_check(old, new, keep, texts):
    differences = 0
    for start in range(0, len(texts), 512):
        batch = texts[start:start+512]
        paired = zip(old.encode_batch(batch), new.encode_batch(batch), strict=True)
        for a, b in paired:
            differences += (a.ids != [keep[i] for i in b.ids] or a.sequence_ids != b.sequence_ids)
    return dict(n=len(texts), differences=differences)


def compare(original, reduced, lang, data):
    previous = {r["id"]: r["prediction"] for r in read(OUT / f"{lang}-base.json")}
    sessions = {}
    changed, baseline_delta = [], []
    for row in data:
        key = tuple(tool["name"] for tool in row["tools"])
        if key not in sessions:
            sessions[key] = [engine.open(lang, row["tools"]) for engine in (original, reduced)]
        before, after = [s.predict(row["text"]) for s in sessions[key]]
        if before != after:
            changed.append(row["id"])
        if previous[row["id"]] != before:
            baseline_delta.append(row["id"])
    return dict(n=len(data), changed=changed, original_vs_saved_base=baseline_delta)


def sizes(folder):
    files = {f: (folder / f).stat().st_size for f in FILES}
    config = read(folder / FILES[0])
    en = sum((PACKAGE / "en" / f).stat().st_size for f in
             ("weights.safetensors", "train.json", "vocab.json", "index.npz", "router.json"))
    return dict(files=files, parameters=config["params"], encoder=sum(files.values()),
                bundle_en=sum(files.values())+en)


def run():
    keep, rows, pieces = export()
    old, new = [Engine(encoder_path=p, normalize_timers=True) for p in (SEMANTIC, DEST)]
    a, b = old.encoder, new.encoder
    assert all(a.tok.id_to_token(i) == b.tok.id_to_token(j) for j, i in enumerate(keep))
    datasets = {lang: cases(lang) for lang in ("en", "ru")}
    sample = sorted(set.union(*(inputs(lang, data) for lang, data in datasets.items())))
    assert all(re.fullmatch("[а-яa-z0-9 ]+", s) for s in sample)
    probes = sorted({s.replace("▁", " ").strip() for s in pieces} - {""})
    info = dict(old=sizes(SEMANTIC), new=sizes(DEST), old_rows=rows, old_vocabulary=a.tok.get_vocab_size(),
                new_vocabulary=len(keep), tensors_verified=True,
                sample=token_check(a.tok, b.tok, keep, sample), probes=token_check(a.tok, b.tok, keep, probes))
    encoded = zip(a.encode(sample), b.encode(sample), strict=True)
    info["vector_differences"] = sum(any(not np.array_equal(x, y) for x, y in zip(pair[0], pair[1], strict=True))
                                     for pair in encoded)
    print(info, flush=True)
    for lang, data in datasets.items():
        info[lang] = compare(old, new, lang, data)
        print(lang, info[lang], flush=True)
    OUT.mkdir(exist_ok=True, parents=True)
    (OUT / "prune.json").write_text(json.dumps(info, indent=2) + "\n")
    (OUT / "prune.md").write_text(report(info), encoding="utf-8")


def report(info):
    def n(i):
        return f"{i:,}".replace(",", " ")
    a, b = info["old"], info["new"]
    rows = [("Токены", info["old_vocabulary"], info["new_vocabulary"]),
            ("Строки таблицы", info["old_rows"], info["new_vocabulary"]),
            ("Параметры MiniLM", a["parameters"], b["parameters"])]
    rows += [(key + ", Б", a["files"][key], b["files"][key]) for key in FILES]
    rows.extend([("Энкодер с токенизатором, Б", a["encoder"], b["encoder"]),
                 ("Весь комплект EN, Б", a["bundle_en"], b["bundle_en"])])
    table = "\n".join(f"| {k} | {n(x)} | {n(y)} |" for k, x, y in rows)
    checks = "\n".join(f"| {lang.upper()} | {info[lang]['n']} | {len(info[lang]['changed'])} | "
                       f"{len(info[lang]['original_vs_saved_base'])} |" for lang in ("en", "ru"))
    saved = a["bundle_en"] - b["bundle_en"]
    pct = f"{100 * saved / a['bundle_en']:.1f}".replace(".", ",")
    return f"""# Сокращение словаря MiniLM без обучения

Отдельная копия в `.local/prune10` экономит **{n(saved)} Б ({pct}%)** относительно комплекта EN. Исходные веса и демо не изменены.

| Показатель | Исходный | Сокращённый |
|---|---:|---:|
{table}

После [нормализации](../../toodles/data.py) текст содержит строчные буквы а–я и a–z, цифры и пробелы. В Unigram оставлены все фрагменты из этих букв, цифр и маркера пробела `▁`, а также специальные токены. Отбор не зависит от тестовых фраз. JSON записан без отступов. Новые номера токенов соответствуют порядку старых номеров среди оставшихся строк. Для каждого номера перенесены веса Q4 и оба коэффициента каждой группы. Все тензоры проверены побайтно после загрузки.

## Проверка

Обратный перевод новых ID в исходные дал {info['sample']['differences']} расхождений на {n(info['sample']['n'])} уникальных строках из запросов, префиксов, описаний и примеров. На {n(info['probes']['n'])} строках из словаря было {info['probes']['differences']} расхождений. Для первой выборки число строк с различиями в векторах предложений или токенов составило {info['vector_differences']}.

| Язык | Запросы | Различия ответов до и после | Отличия оригинала от сохранённой базы |
|---|---:|---:|---:|
{checks}

Сравнивались полные ответы базового маршрутизатора, включая аргументы и отказ. Проверка ограничена этим набором и нормализацией Toodles. Для произвольного Unicode, регистра и пунктуации вне этого пути совпадение не гарантируется.

[Код эксперимента](../../benchmarks/prune10.py) · [Результаты](prune.json) · [Состав исходной модели](size.md)
"""


if __name__ == "__main__":
    run()
