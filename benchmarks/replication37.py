"""Fresh catalog interventions with frozen Compact 32. See docs/protocol37.md."""
import argparse
import csv
from collections import defaultdict
from hashlib import sha256
import json
from pathlib import Path
from random import Random

from tools.check_release import ARCHIVE_SHA256, fingerprint, score, verify_files

OUT = Path(__file__).resolve().parents[1] / "results" / "exp37"
LANGS = ("en", "ru")
ARMS = ("original", "control", "rival", "aligned", "missing")


def rows(name):
    with (OUT / f"{name}.tsv").open(encoding="utf-8", newline="") as file:
        return list(csv.DictReader(file, delimiter="\t"))


def schema(row, lang):
    props = {}
    if row["arity"] == "1":
        props["value"] = dict(type="integer", description="Number" if lang == "en" else "Число")
    return dict(name=row["tool"], description=row["description_" + lang],
                parameters=dict(type="object", required=list(props), properties=props))


def menus(target, rival, context):
    """Three distinct control families and three novel substitutes per target."""
    rng = Random("replication37/" + target["tool"])
    families = defaultdict(list)
    for row in context:
        families[row["family"]].append(row)
    outsiders = [r for r in families.pop("outsider") if r["arity"] == target["arity"]]
    rng.shuffle(outsiders)
    controls = [pair for pair in families.values() if pair[0]["arity"] == target["arity"]]
    for pair, outsider in zip(controls, outsiders, strict=True):
        u, v = rng.sample(pair, 2)
        background = rng.sample([p for p in families.values() if p != pair], 3)
        original = [target, rival, u, v, *(s for p in background for s in p)]
        rng.shuffle(original)

        def replace(old):
            return [outsider if item == old else item for item in original]

        # Position control: the control and aligned menus differ in one slot.
        aligned = [u if t == rival else t for t in replace(u)]
        yield dict(original=original, control=replace(u), rival=replace(rival),
                   aligned=aligned, missing=replace(target))


def batches(lang):
    panel, context = rows("panel"), rows("context")
    for i, target in enumerate(panel):
        rival = panel[i ^ 1]
        for draw, variants in enumerate(menus(target, rival, context)):
            tools = {arm: [schema(t, lang) for t in menu] for arm, menu in variants.items()}
            batch = []
            for n, value in enumerate((10, 15, 20), start=1):
                args = dict(value=value) if target["arity"] == "1" else {}
                batch.append(dict(id=f"{target['tool']}/{draw}/{n}", text=target[lang + str(n)],
                                  family=target["family"], arity=int(target["arity"]),
                                  expected=dict(status="call", tool=target["tool"], arguments=args)))
            yield tools, batch


def manifest():
    return dict(release_sha256=ARCHIVE_SHA256,
                files={p.name: sha256(p.read_bytes()).hexdigest() for p in sorted(OUT.glob("*.tsv"))},
                inputs={lang: fingerprint(list(batches(lang))) for lang in LANGS})
