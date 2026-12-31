#!/bin/sh
# Run from the repository root with Python 3.12. Download only explicitly selected public assets.
set -eu
root=.local/ru
mkdir -p "$root"
"${PYTHON:-python3.12}" -m venv "$root/venv"
python="$root/venv/bin/python"
"$python" -m pip install -r speech/ru/requirements.txt
fetch() {
    if [ ! -f "$root/$1" ]; then
        curl --fail --location --retry 2 "$2" -o "$root/$1.part"
        mv "$root/$1.part" "$root/$1"
    fi
}
src=323ca6982c2238f9a7dd728e769dce09e1bcb908
weights=https://huggingface.co/ai-sage/GigaAM-v4/resolve/5b81216afa29c8b5a1a3e64c424c8416e18c1e5b
fetch giga.zip "https://codeload.github.com/salute-developers/GigaAM/zip/$src"
echo "ebf5be9583bca7f1da466497be1c389f1d0a1b21e20c14ef0fe0ebab06acdea5  $root/giga.zip" | shasum -a 256 -c -
"$python" -m pip install --no-build-isolation --no-deps --no-index "$root/giga.zip"
fetch config.json "$weights/config.json"
fetch model.safetensors "$weights/model.safetensors"
fetch shots.parquet https://huggingface.co/datasets/MERA-evaluation/ruSLUn/resolve/main/data/shots-00000-of-00001.parquet
if [ "${1:-}" = "--golos" ]; then
    data=https://huggingface.co/datasets/bond005/sberdevices_golos_100h_farfield/resolve/c93949f7140beef4adc404e7b54841e957f81c54/data
    fetch golos0.parquet "$data/train-00000-of-00003-066abd799f2fa68d.parquet"
    fetch golos1.parquet "$data/train-00001-of-00003-5a54f288ebe5fa98.parquet"
fi
