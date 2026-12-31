"""Rebuild v0.2 heads in a separate directory and check prediction stability."""
import argparse
import json
from pathlib import Path
from tempfile import mkdtemp

import mlx.core as mx
import numpy as np

from toodles import corpus3, holdout4, real4
from toodles.codec3 import text_rows
from toodles.compare6 import constrain
from toodles.corpus5 import prepare
from toodles.evaluate3 import measure
from toodles.evaluate5 import decode, load_net, selection
from toodles.probes3 import timer_probes
from toodles.route5 import Index
from toodles.runtime import PACKAGE, Engine, routing_text
from toodles.train5 import train


def compare(lang, folder, encoder):
    seed = 101
    reference = PACKAGE/lang
    train(folder, lang, "slots", seed, "mix", 128, prepare(lang, "mix"), 720)
    candidate = folder/f"{lang}-slots-128-mix-{seed}"
    (old, meta), (new, replay) = (load_net(path) for path in (reference, candidate))
    a, b = [mx.load(str(path/"weights.safetensors")) for path in (reference, candidate)]
    if a.keys() != b.keys():
        raise ValueError("Incompatible state dictionaries")
    errors = [float(np.abs(np.asarray(a[k])-np.asarray(b[k])).max()) for k in a]
    counts = dict(same_data_counts=meta["data"] == replay["data"],
                  same_minibatch_order=meta["order"] == replay["order"],
                  max_abs_diff=max(errors), tensors=len(errors),
                  identical_tensors=errors.count(0.), replay_seconds=replay["train_s"])
    model = json.loads((reference/"router.json").read_text())
    index = Index(reference/"index.npz")
    groups = dict(challenge=holdout4.samples(lang)["challenge"], known=corpus3.dataset(lang)["test"],
                  real_dev=real4.dataset(lang)["dev"], timer=timer_probes(lang))
    for key, cases in groups.items():
        inputs = list(text_rows(cases))
        routing = [(routing_text(tokens, lang).split(), tools, None) for tokens, tools, _ in inputs]
        picks = selection(lang, routing, encoder, model, index, model["method"])
        y = [case.labels[-1] for case in cases]
        outputs = [constrain(lang, inputs, picks, decode(net, lang, inputs, picks)) for net in (old, new)]
        counts[key] = dict(n=len(cases), changed=sum(a!=b for a,b in zip(*outputs, strict=True)),
                           hits=[measure(y, output)["hits"] for output in outputs])
    return counts


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root", type=Path, help="Reuse a previous replay or start in this directory")
    args = parser.parse_args()
    folder = args.root or Path(mkdtemp(dir=".local", prefix="replay-"))
    encoder = Engine().encoder
    report = {lang:compare(lang, folder, encoder) for lang in ("ru", "en")}
    Path("results/exp6/replay.json").write_text(json.dumps(report, indent=2)+"\n")
    print(report)
