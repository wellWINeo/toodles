"""Export the original Golos Farfield timer recording for the CLI demo."""
import hashlib
import io
from pathlib import Path
import wave

import pyarrow.parquet as pq


ROOT = Path(__file__).resolve().parents[2] / ".local/ru"
SHA256 = "d1bcd8dbcaf74eb62300d9e007e5fd4de50290c8b8089bdda9147def46428a6d"


def main():
    with (ROOT / "golos0.parquet").open("rb") as source:
        if hashlib.file_digest(source, "sha256").hexdigest() != SHA256:
            raise ValueError("Unexpected SHA-256 for Golos Farfield shard 0")
        source.seek(0)
        batch = next(pq.ParquetFile(source).iter_batches(batch_size=737, columns=["audio"]))
        data = batch["audio"][736].as_py()["bytes"]
    with wave.open(io.BytesIO(data), "rb") as wav:
        if (wav.getframerate(), wav.getnchannels(), wav.getsampwidth()) != (16000, 1, 2):
            raise ValueError("Expected 16 kHz mono PCM16")
    output = ROOT / "golos-0-736.wav"
    output.write_bytes(data)
    print(output)


if __name__ == "__main__":
    main()
