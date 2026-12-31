"""Small fixed in-vocabulary challenge selected from reference text, never from ASR."""
import io
import json

import pyarrow.parquet as pq
import torch

from probe import ROOT, RussianCTC, checked, extract, mono


# Each entry corresponds to the tool and arguments of the reference (zero-based row).
# The corpus provides transcripts only. These labels are local manual annotations.
TIMER5 = [1, 3, 1, 0, 0]
TIMER10 = [1, 4, 1, 0, 0]
TIMER20 = [1, 6, 1, 0, 0]
HALL_ON = [3, 0, 0, 4, 1]

TARGETS = [
    {637: TIMER20, 736: TIMER10, 1294: HALL_ON, 2579: TIMER20, 2907: TIMER5},
    {605: [1, 3, 2, 0, 0], 2155: [1, 5, 1, 0, 0], 2459: TIMER10, 2616: TIMER20},
]


def main():
    torch.set_num_threads(3)
    model = RussianCTC()
    folder = ROOT / "golos"
    rows = []
    for shard, targets in enumerate(TARGETS):
        source = pq.ParquetFile(checked(f"golos{shard}.parquet"))
        data = source.read(columns=["audio", "transcription"])
        for index, label in targets.items():
            dest = folder / f"{shard}-{index}.npz"
            raw = data["audio"][index].as_py()["bytes"]
            reference = data["transcription"][index].as_py()
            row = dict(index=index, shard=shard, reference=reference, label=label,
                       **extract(model, mono(io.BytesIO(raw)), dest))
            rows.append(row)
            print(json.dumps(row, ensure_ascii=False), flush=True)
    (folder / "manifest.json").write_text(json.dumps(rows, indent=2, ensure_ascii=False) + "\n")


if __name__ == "__main__":
    main()
