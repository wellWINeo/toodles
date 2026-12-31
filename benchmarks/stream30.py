"""Reproduce the local WebSocket comparison of Compact 28 and 30.

Run from the repository root with .venv/bin/python -B -m benchmarks.stream30.
"""
import asyncio
import json
from pathlib import Path
from unittest.mock import patch

from benchmarks import stream28


OUT = Path("results/exp30/stream.json")


async def main():
    result = {}
    for version in (28, 30):
        with patch.object(stream28.preview, "VERSION", version):
            result[version] = await stream28.run(version)
    OUT.write_text(json.dumps(result, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    for lang in stream28.SCENARIOS:
        samples = [run[lang]["sample"] for run in result.values()]
        if len({s["sha256_pcm"] for s in samples}) != 1:
            raise RuntimeError(f"Different {lang} audio samples")
    failed = [(v, lang, probe) for v, runs in result.items() for lang, rows in runs.items()
              for probe, row in rows.items() if probe != "backend" and not row["correct"]]
    if failed:
        raise SystemExit(f"Unexpected predictions: {failed}")


if __name__ == "__main__":
    asyncio.run(main())
