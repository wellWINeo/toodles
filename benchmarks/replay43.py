"""Replay the three English routers on an independent JSON list of exp42 cases.

    python -m benchmarks.replay43 cases.json > report.json

Use '-' to read stdin. The run(rows) API accepts a list or a JSON file path.
Build sky-route as described in benchmarks.sky43 before the first run.
Evaluation uses the released thresholds, with no tuning. S6 reads the first
sentence of each description up to 30 words and supports up to seven tools.
Each model returns a panel with per-row results and summary counts. S6 also
reports raw_summary before fusion. The report is written only to stdout.
"""
import argparse
import json
from pathlib import Path
import sys

from benchmarks import kmini43, sky43
from benchmarks.peers42 import manifest


def run(rows, *, fetch=False):
    if isinstance(rows, (str, Path)):
        rows = json.loads(Path(rows).read_text(encoding="utf-8"))
    if not isinstance(rows, list) or not rows:
        raise ValueError("Expected a non-empty JSON list of cases")
    manifest(rows)  # Check IDs, menus, targets and text lengths independently of the models.
    if any(not 1 <= len(r["tools"]) <= 7 for r in rows):
        raise ValueError("All cases must have one to seven tools for S6")
    sky43.verify_runtime()
    meta = kmini43.prepare(fetch)
    report = {"kmini": dict(meta=meta, panel=kmini43.evaluate(rows))}
    for name in sky43.MODELS:
        report[name] = sky43.evaluate(rows, name, fetch)
    return report


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("cases", help="JSON file or '-' for stdin")
    parser.add_argument("--fetch", action="store_true", help="Download missing pinned assets")
    args = parser.parse_args()
    report = run(json.load(sys.stdin) if args.cases == "-" else args.cases, fetch=args.fetch)
    print(json.dumps(report, ensure_ascii=False, allow_nan=False, separators=(",", ":")))


if __name__ == "__main__":
    main()
