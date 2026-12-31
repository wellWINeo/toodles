"""Train the chosen small decoders from scratch and assemble local artifacts."""
import hashlib
import json
from pathlib import Path
import shutil
import numpy as np

from .corpus5 import prepare,training
from .data import words
from .route5 import OUT
from .runtime import PACKAGE,SEMANTIC
from .semantic4 import Semantic
from .train5 import train


def export_language(lang):
    dest=PACKAGE/lang
    dest.mkdir(exist_ok=True,parents=True)
    data=prepare(lang,"mix")
    train(Path(".local/release6"),lang,"slots",101,"mix",128,data,720)
    source=Path(".local/release6")/f"{lang}-slots-128-mix-101"
    for filename in ("weights.safetensors","train.json"):
        shutil.copyfile(source/filename,dest/filename)
    model=json.loads((OUT/f"{lang}-router.json").read_text())["model"]
    model["method"]="anchored"
    (dest/"router.json").write_text(json.dumps(model,indent=2)+"\n")
    shutil.copyfile(OUT/f"{lang}-index.npz",dest/"index.npz")
    mix,_=training(lang)
    observed={w for cases in mix.values() for c in cases for w in words(c.text)}
    (dest/"vocab.json").write_text(json.dumps(["<pad>","<unk>"]+sorted(observed),ensure_ascii=False)+"\n")
    return {f.name:hashlib.sha256(f.read_bytes()).hexdigest() for f in sorted(dest.iterdir()) if f.is_file()}


def build():
    source=Semantic(bits=4)
    source.export(SEMANTIC)
    local=Semantic(SEMANTIC,bits=4)
    for phrase in ("сравнение моделей","embedding roundtrip"):
        np.testing.assert_array_equal(source.encode([phrase])[0][0],local.encode([phrase])[0][0])
    manifest={lang:export_language(lang) for lang in ("ru","en")}
    (PACKAGE/"checksums.json").write_text(json.dumps(manifest,indent=2)+"\n")


if __name__=="__main__":
    build()
