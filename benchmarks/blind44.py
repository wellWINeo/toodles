"""Score a fixed, independent English tool-transfer panel with the E42 metrics."""
import argparse
from copy import deepcopy
from pathlib import Path

from benchmarks import peers42 as p

DEFAULT = p.ROOT / "benchmarks/panel44.json"
SHA256 = "8a44c7fe757a96d8ea8930b4b53db69f14d6f70523265ee746a8df5bc2d10d57"


def verified(path=DEFAULT):
    path = Path(path)
    if p.digest(path) != SHA256:
        raise ValueError("The E44 panel differs from the frozen input")
    rows = p.read(path)
    manifest = p.manifest(rows)
    groups = dict(call=48, missing=48, near=24, cancel=12, prohibit=12)
    if manifest["groups"] != groups or manifest["calls"] != 48:
        raise ValueError("Unexpected E44 group counts")
    for positive, removed, extra in zip(rows[::3], rows[1::3], rows[2::3], strict=True):
        target = positive["expected"]["tool"]
        remainder = [tool for tool in positive["tools"] if tool["name"] != target]
        if (len(remainder) != 3 or removed["tools"] != remainder or
                removed["text"] != positive["text"] or extra["tools"] != positive["tools"] or
                removed["expected"] != p.REJECT or extra["expected"] != p.REJECT):
            raise ValueError(f"Unpaired contrast for {positive['id']}")
    return rows


def evaluate(bind, path=DEFAULT):
    """Use a fresh session per ordered menu, exposing only tools and the query."""
    rows = verified(path)
    predictors, records = {}, []
    for case in rows:
        key = p.digest_ordered(case["tools"])
        if key not in predictors:
            session = bind("en", deepcopy(case["tools"]))
            predictors[key] = getattr(session, "predict", session)
        prediction = deepcopy(predictors[key](case["text"]))
        records.append(dict(id=case["id"], prediction=prediction))
    return dict(input_hash=p.fingerprint(rows), ordered_hash=p.digest_ordered(rows),
                summary=p.summarize(rows, records), results=records)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--input", type=Path, default=DEFAULT)
    parser.add_argument("--output", type=Path, default=p.ROOT / "results/exp44/tact.json")
    parser.add_argument("--check", action="store_true", help="Check panel integrity without inference")
    args = parser.parse_args()
    if args.check:
        print(SHA256, p.manifest(verified(args.input)))
        return
    if args.input.resolve() == args.output.resolve():
        parser.error("Choose distinct input and output paths")
    bind, meta = p.builtin("tact")
    result = evaluate(bind, args.input)
    p.save(args.output, dict(meta=meta, panels={"blind": result}))
    print(result["summary"])


if __name__ == "__main__":
    main()
