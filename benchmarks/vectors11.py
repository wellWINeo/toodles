"""One-time static word distillation from the local Q4 encoder, no held-out sources."""
from collections import Counter
import json
from pathlib import Path
import re
import numpy as np

from toodles.data import words

CACHE = Path(".local/compact11")
LIMIT = 9300
DIMS = 80


def dictionary(lang):
    groups = {"+": [], "=": []}
    for line in Path("benchmarks/lex11.txt").read_text().splitlines():
        if line and not line.startswith("#"):
            s = line[1:].split("|")[int(lang == "ru")]
            groups[line[0]].append(list(dict.fromkeys(s.split())))
    assert len(groups["+"]) % 2 == 0
    return groups


def compile_bank(lang, teacher, freq):
    from toodles.runtime import SEMANTIC
    lex = dictionary(lang)
    pattern = r"[a-z]{3,}" if lang == "en" else r"[а-я]{3,}"
    model = json.loads((SEMANTIC/"tokenizer.json").read_text())["model"]
    stock = [s[1:] for s,r in model["vocab"] if s.startswith("▁")]
    # Use the EN monolingual tokenizer, if requested by this experiment, as
    # a deterministic word list only. It never needs to be loaded at inference.
    if lang == "en":
        from toodles.semantic4 import HUB
        file = HUB/"models--sentence-transformers--all-MiniLM-L6-v2/snapshots/fa97f6e7cb1a59073dff9e6b13e2715cf7475ac9/vocab.txt"
        stock = file.read_text().splitlines()
    initial = [w for family in lex.values() for g in family for x in g for w in words(x)]
    vocab = list(dict.fromkeys(s for s in initial+[w for w,_ in freq.most_common(3200)]+stock
                               if re.fullmatch(pattern,s)))[:LIMIT]
    a = np.stack([e[0] for e in teacher.encode(vocab)]).astype(np.float64)
    a -= a.mean(0)
    _, v = np.linalg.eigh(a.T@a)
    z = a@v[:,::-1][:,:DIMS]
    z = np.clip(np.round(7*z / np.max(abs(z),1,keepdims=True)), -7, 7).astype(np.uint8)
    np.savez(CACHE/f"{lang}.npz", codes=(z[:,::2]&15) | (z[:,1::2]<<4))
    (CACHE/f"{lang}.json").write_text(json.dumps(dict(lang=lang,vocab=vocab,lex=lex),
                                                 ensure_ascii=False,separators=(",",":")))
    print(lang,len(vocab),len(lex["+"]),len(lex["="]),flush=True)


def build():
    from toodles import real4
    from toodles.runtime import SEMANTIC
    from toodles.semantic4 import Semantic
    CACHE.mkdir(parents=True,exist_ok=True)
    freq = {"ru":Counter(),"en":Counter()}
    for lang, _, row, text in real4._sources():
        if row["partition"]=="train":
            freq[lang].update(words(text))
    teacher = Semantic(SEMANTIC,bits=4)
    for lang in freq:
        compile_bank(lang,teacher,freq[lang])


if __name__=="__main__":
    build()
