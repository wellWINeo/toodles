"""Reproduce the EN size comparison from local artifacts, without loading model code."""

import gzip
import json
import math
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
TACT = ROOT / ".local/tact8/weights"
MINI = ROOT / ".local/semantic-q4"
EN = ROOT / "results/models/en"
OUT = ROOT / "results/exp10"


def read(path):
    return json.loads(path.read_bytes())


def inventory(path, classify):
    """Count logical weights separately from quantization side data and file headers."""
    with path.open("rb") as stream:
        length = int.from_bytes(stream.read(8), "little")
        tensors = json.loads(stream.read(length))
    tensors.pop("__metadata__", None)
    parts = {}
    for key, tensor in tensors.items():
        start, end = tensor["data_offsets"]
        size = end - start
        assert size == math.prod(tensor["shape"]) * {"F16": 2, "F32": 4, "U32": 4, "U8": 1}[tensor["dtype"]]
        group, bits = classify(key, tensor)
        part = parts.setdefault(group, {"parameters": 0, "data": 0, "quantization": 0})
        if bits:
            part["parameters"] += size * 8 // bits
            part["data"] += size
        else:
            part["quantization"] += size
    payload = sum(p["data"] + p["quantization"] for p in parts.values())
    count = sum(p["parameters"] for p in parts.values())
    assert payload + length + 8 == path.stat().st_size
    return dict(parts=parts, parameters=count, fp16_payload=2 * count, header=length + 8,
                file=path.stat().st_size), tensors


def tact_part(name, tensor):
    if name.endswith(".g"):
        return "norm", 16
    emb = name.split(".")[0] == "emb"
    group = "word" if emb else name.split(".")[0]
    return group, 0 if name.endswith(".scale") else (4 if emb else 2)


def mini_part(name, tensor):
    if "#" in name:
        group = "word" if name.startswith("embeddings.") else "enc"
        return group, 4 if name.endswith("#0") else 0
    if "LayerNorm" in name:
        return "norm", 16
    return ("position_and_type" if name.startswith("embeddings.") else "bias"), 16


def slots_part(name, tensor):
    if name.startswith(("encoder.", "decoder.")):
        return ("norm" if len(tensor["shape"]) == 1 else name[:3]), 32
    return {"embed": "word", "position": "position_and_type", "type": "position_and_type"}.get(
        name.split(".")[0], name.split(".")[0]), 32


def sizes(folder, names):
    return {name: (folder / name).stat().st_size for name in names.split()}


def measure():
    cfg, meta = read(TACT / "config.json"), read(MINI / "encoder.json")
    tact, _ = inventory(TACT / "tact.safetensors", tact_part)
    mini, layers = inventory(MINI / "quantized.safetensors", mini_part)
    slots, heads = inventory(EN / "weights.safetensors", slots_part)
    assert mini["parameters"] == meta["params"] and meta["bits"] == 4
    assert mini["file"] - mini["header"] == meta["bytes"]
    assert slots["parameters"] == read(EN / "train.json")["params"]
    assert tact["parts"]["word"]["parameters"] == cfg["vocab"] * cfg["d"]
    tact.update(vocabulary=cfg["vocab"], width=cfg["d"], encoder_repeats=cfg["enc_iters"],
                decoder_repeats_per_step=cfg["dec_iters"])
    tok = read(MINI / "tokenizer.json")
    compact = json.dumps(tok, ensure_ascii=False, separators=(",", ":")).encode()
    assert json.loads(compact) == tok
    mini.update(vocabulary=len(tok["model"]["vocab"]),
                embedding_rows=layers["embeddings.word_embeddings.weight#0"]["shape"][0],
                width=layers["embeddings.position_embeddings.weight"]["shape"][1],
                distinct_layers=len({k.split(".")[2] for k in layers if k.startswith("encoder.layer.")}),
                compact_tokenizer=len(compact), compact_tokenizer_gzip9=len(gzip.compress(compact, 9, mtime=0)))
    slots.update(vocabulary_entries=len(read(EN / "vocab.json")),
                 encoder_norm_sets=len({k.split(".")[2] for k in heads if k.startswith("encoder.norms.")}),
                 decoder_norm_sets=len({k.split(".")[2] for k in heads if k.startswith("decoder.norms.")}))
    t = sizes(TACT, "tact.safetensors tokenizer.model config.json")
    m = sizes(MINI, "quantized.safetensors tokenizer.json encoder.json")
    e = sizes(EN, "weights.safetensors vocab.json train.json index.npz router.json")
    disk = dict(tact=sum(t.values()), toodles_en=sum(m.values()) + sum(e.values()))
    s = sum(e[k] for k in ("weights.safetensors", "vocab.json", "train.json"))
    enc_data, word_data = (mini["parts"][k]["data"] for k in ("enc", "word"))
    q2 = mini["file"] - enc_data // 2
    scenarios = dict(minilm_q2_linear=q2, minilm_q2_linear_and_words=q2 - word_data // 2,
                     minilm_q2_all_parameters_only=mini["parameters"] // 4,
                     en_compact_tokenizer=disk["toodles_en"] - m["tokenizer.json"] + len(compact),
                     en_slots_only=s, remaining_to_tact=disk["tact"] - s)
    return dict(unit="bytes", tact=tact, minilm=mini, slots_en=slots, disk=disk,
                files=dict(tact=t, minilm=m, en=e), scenarios=scenarios)


def fmt(n):
    return f"{n:,}".replace(",", " ")


def report(data):
    a, b, c = data["tact"], data["minilm"], data["slots_en"]
    f, d, s = data["files"], data["disk"], data["scenarios"]
    word = b["parts"]["word"]
    emb = word["data"] + word["quantization"]
    source = "https://github.com/Glimmer-X/TACT-tiny-function-calling-model/blob/194f93902d60180a5ff8990407bc165dcbac7a5b/tact"
    meta = read(MINI / "encoder.json")
    model = f"https://huggingface.co/{meta['repo']}/tree/{meta['revision']}"
    ratio = f"{d['toodles_en']/d['tact']:.2f}".replace(".", ",")
    share = f"{100 * emb / b['file']:.1f}".replace(".", ",")
    rows = []
    for key, label in [("word", "Токены"), ("enc", "Матрицы энкодера"), ("dec", "Матрицы декодера"),
                       ("position_and_type", "Позиции и типы"), ("norm", "Нормализация"),
                       ("bias", "Смещения линейных слоёв")]:
        cells = []
        for net in (a, b):
            part = net["parts"].get(key)
            cells.append(" | ".join(fmt(v) for v in part.values()) if part else "— | — | —")
        rows.append(f"| {label} | {' | '.join(cells)} |")
    table = "\n".join(rows)
    return f"""# Почему Toodles v0.2 крупнее TACT

Английская версия Toodles занимает **{fmt(d['toodles_en'])} Б**, TACT занимает **{fmt(d['tact'])} Б**. Разница в {ratio} раза. Таблица токенов MiniLM с коэффициентами занимает {fmt(emb)} Б ({share}% файла весов). Размер таблицы MiniLM составляет {fmt(b['embedding_rows'])} × {b['width']}, у TACT — {fmt(a['vocabulary'])} × {a['width']}.

## Файлы на диске

| Состав | TACT, байт | Toodles EN, байт |
|---|---:|---:|
| Веса TACT или MiniLM | {fmt(a['file'])} | {fmt(b['file'])} |
| Токенизатор | {fmt(f['tact']['tokenizer.model'])} | {fmt(f['minilm']['tokenizer.json'])} |
| Конфигурация | {fmt(f['tact']['config.json'])} | {fmt(f['minilm']['encoder.json'])} |
| Веса slots, FP32 | — | {fmt(c['file'])} |
| vocab.json + train.json | — | {fmt(f['en']['vocab.json']+f['en']['train.json'])} |
| index.npz + router.json | — | {fmt(f['en']['index.npz']+f['en']['router.json'])} |

Размеры получены суммированием длин файлов в каталогах моделей. Код, зависимости и оперативная память исключены. В словаре MiniLM {fmt(b['vocabulary'])} токена. В таблице на {b['embedding_rows']-b['vocabulary']} строк больше.

## Что лежит в safetensors

В таблице для каждой модели указаны число уникальных параметров, байты самих значений и дополнительные байты коэффициентов квантования.

| Компонент | TACT, шт. | Байт | Коэф. | MiniLM, шт. | Байт | Коэф. |
|---|---:|---:|---:|---:|---:|---:|
{table}
| Заголовок файла | — | {fmt(a['header'])} | — | — | {fmt(b['header'])} | — |
| Всего параметров | **{fmt(a['parameters'])}** | | | **{fmt(b['parameters'])}** | | |
| Эквивалент FP16 без заголовка | | **{fmt(a['fp16_payload'])}** | | | **{fmt(b['fp16_payload'])}** | |

[TACT]({source}/model.py) применяет один блок энкодера {a['encoder_repeats']} раз при обработке запроса. На каждом шаге генерации один блок декодера выполняется {a['decoder_repeats_per_step']} раза. Для итераций хранятся отдельные коэффициенты нормализации. Вход и выход используют одну таблицу. [Упаковка]({source}/weights.py) даёт 2 бита на троичный вес блока и 4 бита на значение таблицы. [Загрузчик]({source}/pipeline.py) разворачивает веса в FP32.

[MiniLM]({model}) хранит {b['distinct_layers']} разных блоков энкодера. Веса матриц и токенов занимают по 4 бита плюс два FP16 на 64 веса. В отдельной модели slots {fmt(c['parameters'])} параметров ({fmt(c['fp16_payload'])} Б в FP16), один набор матриц энкодера и один набор матриц декодера. Число наборов коэффициентов нормализации в энкодере и декодере равно {c['encoder_norm_sets']} и {c['decoder_norm_sets']} соответственно.

## Что можно сократить

- **Без обучения.** Компактная сериализация JSON токенизатора с проверкой равенства разобранных данных даёт {fmt(b['compact_tokenizer'])} Б. Весь EN-комплект занял бы {fmt(s['en_compact_tokenizer'])} Б. Gzip уровня 9 даёт {fmt(b['compact_tokenizer_gzip9'])} Б только для передачи токенизатора.
- **Расчёт для 2 бит.** При тех же коэффициентах и заголовке MiniLM занял бы {fmt(s['minilm_q2_linear'])} Б при сжатии лишь матриц блоков или {fmt(s['minilm_q2_linear_and_words'])} Б вместе с таблицей токенов. При 2 битах на каждый параметр без служебных данных потребуется {fmt(s['minilm_q2_all_parameters_only'])} Б. Качество при таком сжатии не проверялось.
- **Без MiniLM, индекса и router.json.** Файлы weights.safetensors, vocab.json и train.json из EN занимают {fmt(s['en_slots_only'])} Б. До размера TACT остаётся {fmt(s['remaining_to_tact'])} Б на новый классификатор и примеры. Точность такой замены из размеров файлов не следует.

[Воспроизведение](../../benchmarks/size10.py) · [Все измерения](size.json) · [EN-артефакты](../models/en/)
"""


if __name__ == "__main__":
    data = measure()
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / "size.json").write_text(json.dumps(data, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    (OUT / "size.md").write_text(report(data), encoding="utf-8")
    print(data["disk"], data["scenarios"])
