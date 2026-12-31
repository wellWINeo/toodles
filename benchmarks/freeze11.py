"""Record immutable compact packages and the development runs before comparison."""
from pathlib import Path
import json

from benchmarks.compare8 import digest, save
from benchmarks.train11 import OUT, CACHE
from toodles.compact11 import DEFAULT


def packages():
    return {lang:{p.name:dict(bytes=p.stat().st_size,sha256=digest(p))
                  for p in sorted((DEFAULT/lang).glob("*")) if p.is_file()}
            for lang in ("en","ru")}


def freeze():
    trials = {p.stem:json.loads(p.read_text()) for p in sorted(CACHE.glob("*-fit.json"))}
    assert len(trials)==24
    sizes = {k:sum(f["bytes"] for f in files.values()) for k,files in packages().items()}
    assert sum(sizes.values())<2458093
    manifest = dict(packages=packages(),bytes=sizes,combined_bytes=sum(sizes.values()),
                    primary="plus-5-mid",preview="live-3-mid",decoder="int8+copy",
                    sources={k:digest(Path(k)) for k in (
                        "docs/protocol11.md","toodles/compact11.py","toodles/weights11.py","toodles/copy11.py",
                        "toodles/runtime.py","benchmarks/lex11.txt","benchmarks/vectors11.py",
                        "benchmarks/train11.py","benchmarks/catalog11.py","benchmarks/novel11.py")})
    save(OUT/"trials.json",trials)
    save(OUT/"manifest.json",manifest)
    print(sizes,manifest["combined_bytes"])


if __name__=="__main__":
    freeze()
