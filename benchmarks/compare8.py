"""Paired, single-request evaluation. Use separate processes for Torch and MLX."""
import argparse
from collections import Counter, defaultdict
import hashlib
import json
from pathlib import Path
import platform
import resource
import subprocess
import sys
import time

import numpy as np

STORE = Path(".local/tact8")
SRC = STORE / "src"
WEIGHTS = STORE / "weights"
OUT = Path("results/exp8")
REPO = "Glimmer-X/TACT-tiny-function-calling-model"
GIT_REV = "194f93902d60180a5ff8990407bc165dcbac7a5b"
HF_REV = "3f5084063662eec2b5e65c48522b68cc4f45a59d"
HASH = {
    "config.json": "ef67ebc758c874ea1a0c242230482e101254b2db373b48590cb8626851c92d9d",
    "tact.safetensors": "7c8503f2db49b1ef489e256bb0e50823e1a540a6ac0f1b8a9160b758ccb70897",
    "tokenizer.model": "a202bcb6f6c2b6cf0a7345bbf6f5a37289b01cc173aa408c72da603b22757c0a",
}


def save(path, data):
    path.parent.mkdir(exist_ok=True, parents=True)
    path.write_text(json.dumps(data, ensure_ascii=False, indent=2, allow_nan=False) + "\n")


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def verify(fetch=False):
    if fetch and not SRC.exists():
        subprocess.run(["git", "clone", "https://github.com/" + REPO, str(SRC)], check=True)
        subprocess.run(["git", "-C", str(SRC), "checkout", "--detach", GIT_REV], check=True)
    if subprocess.check_output(["git", "-C", str(SRC), "rev-parse", "HEAD"], text=True).strip() != GIT_REV:
        raise ValueError(f"Expected TACT commit {GIT_REV}")
    subprocess.run(["git", "-C", str(SRC), "diff", "--exit-code", "HEAD", "--", "tact", "eval_sets"], check=True)
    for name, checksum in HASH.items():
        path = WEIGHTS / name
        if fetch and not path.exists():
            path.parent.mkdir(parents=True, exist_ok=True)
            url = f"https://huggingface.co/{REPO}/resolve/{HF_REV}/{name}"
            temp = path.with_suffix(".part")
            subprocess.run(["curl", "-q", "--proto", "=https", "-fsSL", "--retry", "2",
                            "--max-time", "90", "-o", str(temp), url], check=True)
            if digest(temp) != checksum:
                raise ValueError("Invalid asset " + name)
            temp.replace(path)
        if digest(path) != checksum:
            raise ValueError("Wrong TACT weights: " + name)


def project_rows():
    from toodles.real4 import dataset
    for i, case in enumerate(dataset("en")["test"]):
        expected = case.labels[-1]
        yield dict(id=f"massive-{i}", text=case.text.strip(), group=case.kind,
                   expected=expected, tools=case.tools, target=expected.get("tool"))


def official_rows():
    """Only unmodified compatible catalogs. Do not silently drop other tools."""
    from toodles.data import words, LENGTH
    from toodles.infer3 import validate_tools
    for path in sorted((SRC / "eval_sets").glob("*.jsonl")):
        for i, line in enumerate(path.read_text().splitlines()):
            record = json.loads(line)
            try:
                validate_tools(record["functions"])
            except ValueError:
                continue
            for j, r in enumerate(record["requests"]):
                if len(r["calls"]) > 1 or len(words(r["request"])) > LENGTH:
                    continue
                expected = from_calls(r["calls"])
                yield dict(id=f"{path.stem}-{i}-{j}", text=r["request"], group=path.stem,
                           expected=expected, tools=record["functions"], target=expected.get("tool"))


def from_calls(calls):
    if calls is None:
        return dict(status="invalid")
    if len(calls) == 0:
        return dict(status="no_call")
    if len(calls) > 1:
        return dict(status="multiple", calls=calls)
    return dict(status="call", tool=calls[0]["name"], arguments=calls[0].get("arguments", {}))


def valid(call, tools):
    spec = next((t["parameters"] for t in tools if t["name"] == call["name"]), None)
    if spec is None or not isinstance(call.get("arguments"), dict):
        return False
    values = call["arguments"]
    types = dict(string=str, integer=int, boolean=bool)
    return set(values) == set(spec["required"]) and all(
        type(values[k]) is types[prop["type"]] for k, prop in spec["properties"].items())


def key(obj, fold=True):
    # JSON distinguishes true from 1. Never coerce string numbers or keys.
    def convert(x):
        if isinstance(x, str) and fold:
            return " ".join(x.split()).casefold()
        return x
    return json.dumps([obj.get("tool"), {k:convert(v) for k,v in obj["arguments"].items()}],
                      ensure_ascii=False, sort_keys=True)


def assess(row, got):
    wanted = row["expected"]
    pos = wanted["status"] == "call"
    status = got["status"]
    calls = got.get("calls", [])
    if status == "call":
        calls = [dict(name=got["tool"], arguments=got["arguments"])]
    any_valid = any(valid(c, row["tools"]) for c in calls)
    foreign = any(c["name"] not in [t["name"] for t in row["tools"]] for c in calls)
    right_name = pos and status in ("call", "incomplete") and got.get("tool") == wanted["tool"]
    strict = right_name and any_valid and key(wanted, False) == key(got, False)
    exact = right_name and any_valid and key(wanted) == key(got)
    return dict(positive=pos, selected=right_name, hit=exact, strict=strict,
                reject=status=="no_call", attempt=bool(calls) or status=="incomplete",
                foreign=foreign, multiple=status=="multiple", incomplete=status=="incomplete",
                invalid=status=="invalid" or (bool(calls) and not any_valid),
                valid=any_valid, false=not pos and any_valid)


def metrics(rows):
    pos = [r for r in rows if r["positive"]]
    neg = [r for r in rows if not r["positive"]]
    return dict(n=len(rows), calls=len(pos), negatives=len(neg),
                hits=sum(r["hit"] for r in pos), selected=sum(r["selected"] for r in pos),
                strict=sum(r["strict"] for r in pos),
                correct=sum(r["hit"] for r in pos) + sum(r["reject"] for r in neg),
                **{f"neg_{k}":sum(r[k] for r in neg) for k in ("attempt","false","reject","foreign","incomplete")},
                **{k:sum(r[k] for r in rows) for k in ("foreign","invalid","multiple","incomplete")})


def prepare():
    from benchmarks.novel8 import cases
    from toodles.corpus5 import training, key as text_key
    from toodles.infer3 import validate_tools
    verify()
    audit = {}
    groups = {"massive": list(project_rows()), "official": list(official_rows())}
    for lang in ("en","ru"):
        sample = cases(lang)
        mix, _ = training(lang)
        train = {text_key(c.text) for pool in mix.values() for c in pool}
        old = {t["name"] for pool in mix.values() for c in pool for t in c.tools}
        audit[lang] = dict(text_overlap=sum(text_key(r["text"]) in train for r in sample),
                           names_in_training=sorted({r["target"] for r in sample} & old),
                           groups=dict(Counter(r["group"] for r in sample)))
        groups["novel_"+lang] = sample
    for name, rows in groups.items():
        assert len({r["id"] for r in rows}) == len(rows)
        for row in rows:
            validate_tools(row["tools"])
            if row["expected"]["status"]=="call":
                assert assess(row,row["expected"])["hit"], row["id"]
        save(STORE / (name+".json"), rows)
    audit["sha256"] = {name:digest(STORE / (name+".json")) for name in groups}
    save(OUT / "inputs.json", audit)
    print(audit, flush=True)


def inputs(name):
    path = STORE / (name+".json")
    if digest(path) != json.loads((OUT/"inputs.json").read_text())["sha256"][name]:
        raise ValueError("Mismatched inputs")
    return json.loads(path.read_text())


def runner(system, language="en"):
    if system == "tact":
        verify()
        sys.path.insert(0, str(SRC.resolve()))
        import tact
        import torch
        torch.set_num_threads(3)
        model = tact.load(WEIGHTS)
        def bind(lang, tools):
            assert lang == "en"
            ids = model.tokenizer.encode(tact.text.functions_text(tools))
            assert len(ids) <= tact.pipeline.MAX_FUNCTION_TOKENS
            assert all(len(t["description"]) <= tact.text.DESC_CHARS for t in tools)
            bound = model.bind(tools)
            def predict(text):
                raw = bound.raw([text])[0]
                result = from_calls(tact.text.parse_calls(raw))
                if result["status"] == "invalid":
                    result["raw"] = raw
                return result
            return predict
        files = list(WEIGHTS / k for k in HASH)
        info = dict(device="cpu", threads=torch.get_num_threads(), torch=torch.__version__,
                    code=GIT_REV, weights=HF_REV, params=sum(v.numel() for v in model.model.state_dict().values()))
    else:
        import mlx.core as mx
        from toodles.runtime import Engine, SEMANTIC, PACKAGE
        if system == "toodles_cpu":
            mx.set_default_device(mx.cpu)
        model = Engine(normalize_timers=True)
        def bind(lang, tools):
            return model.open(lang, tools).predict
        files = list(SEMANTIC.glob("*")) + list((PACKAGE/language).glob("*"))
        info = dict(device=str(mx.default_device()), mlx=mx.__version__,
                    encoder=model.encoder.params, decoder=json.loads((PACKAGE/language/"train.json").read_text())["params"])
    info.update(files={str(f.relative_to(Path.cwd()) if f.is_absolute() else f):f.stat().st_size
                       for f in files if f.is_file()}, python=platform.python_version())
    info["bytes"] = sum(info["files"].values())
    return bind, info


def percentiles(values):
    return [round(float(x),3) for x in np.percentile(values, [50,95])]


def run(system, splits):
    language = None
    for split in splits:
        rows = inputs(split)
        lang = "ru" if split=="novel_ru" else "en"
        if language != lang:
            bind, meta = runner(system, lang)
            language = lang
        grouped = defaultdict(list)
        for row in rows:
            grouped[json.dumps(row["tools"],ensure_ascii=False)].append(row)
        warm = bind(lang, rows[0]["tools"])
        for row in rows[:5]:
            warm(row["text"])
        del warm
        records, preparation = [], []
        for batch in grouped.values():
            start = time.perf_counter()
            predict = bind(lang, batch[0]["tools"])
            preparation.append(1000*(time.perf_counter()-start))
            for row in batch:
                start = time.perf_counter()
                got = predict(row["text"])
                ms = 1000*(time.perf_counter()-start)
                records.append(dict(id=row["id"], group=row["group"], target=row["target"],
                                    ms=round(ms,4), prediction=got, **assess(row,got)))
                if len(records)%50 == 0:
                    print(system,split,len(records),flush=True)
        stats = metrics(records)
        stats.update(query_ms=percentiles([r["ms"] for r in records]), bind_ms=percentiles(preparation),
                     catalogs=len(grouped), process_peak_rss=resource.getrusage(resource.RUSAGE_SELF).ru_maxrss)
        save(OUT / f"{system}-{split}.json", dict(meta=meta, summary=stats,
             input_hash=digest(STORE/(split+".json")), results=records))
        print(system,split, stats, flush=True)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("op", choices=("fetch","prepare","toodles","toodles_cpu","tact"))
    parser.add_argument("splits", nargs="*")
    args = parser.parse_args()
    if args.op == "fetch":
        verify(fetch=True)
    elif args.op == "prepare":
        prepare()
    else:
        run(args.op, args.splits or ["novel_en","massive","official"])
